import argparse
import hashlib
from ipaddress import ip_address
import json
from math import isfinite
import sys
import time
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from hazard_worker.contracts import AnalysisResult, make_input
from hazard_worker.validation import validate_input, validate_proposal


PROFILE = "deterministic.v1"
VERSION = "synthetic-presentation.v1"


class RefuseRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        raise ValueError("presentation API redirects are not permitted")


class LocalAPI:
    def __init__(self, base_url):
        origin = urlsplit(base_url)
        try:
            loopback = ip_address(origin.hostname or "").is_loopback
            valid_port = origin.port is None or 1 <= origin.port <= 65535
        except ValueError:
            loopback, valid_port = False, False
        if (origin.scheme != "http" or not loopback or not valid_port
                or origin.username is not None or origin.password is not None
                or origin.path not in {"", "/"} or origin.query or origin.fragment):
            raise ValueError("base URL must be an explicit loopback HTTP origin without credentials or path")
        self.base_url = base_url.rstrip("/")
        self.opener = build_opener(ProxyHandler({}), RefuseRedirects())

    def request(self, path, payload=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
        request = Request(self.base_url + path, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with self.opener.open(request, timeout=5) as response:
                return json.load(response)
        except HTTPError as error:
            raise ValueError(f"presentation API returned HTTP {error.code} for {path}") from error


def prepare(api):
    profiles = api.request("/v1/analysis-profiles")
    if not any(profile["profile_id"] == PROFILE for profile in profiles["items"]):
        raise ValueError("deterministic.v1 profile is required; no other profile will be used")
    jobs = []
    for case in fixture()["cases"]:
        imported = api.request("/v1/imports/asrs", case["import"])
        ident = quote(imported["report_id"], safe="")
        job = api.request(f"/v1/reports/{ident}/analysis-jobs", {
            "narrative_version": VERSION, "profile_id": PROFILE,
        })
        jobs.append({"name": case["name"], "report_id": imported["report_id"],
                     "job_id": job["job_id"], "state": job["state"]})
    return {"scope": "synthetic-presentation-only", "real_inference": False,
            "operational_approval": False, "reviews_created": 0, "jobs": jobs}


def inspect_case(api, case, require_reviews):
    expected = case["import"]
    ident = quote(expected["input"]["report_id"], safe="")
    detail = api.request(f"/v1/incidents/{ident}")
    narratives = [entry for entry in detail["narratives"] if entry["narrative_version"] == VERSION]
    if detail["acn"] != expected["acn"] or len(narratives) != 1:
        raise ValueError("presentation source identity differs from fixture")
    if narratives[0] != {key: entry for key, entry in expected["input"].items() if key != "schema_version"} | {"source_revision": VERSION}:
        raise ValueError("presentation narrative or provenance differs from fixture")
    jobs = [job for job in detail["jobs"] if job["profile_id"] == PROFILE and job["narrative_version"] == VERSION]
    if len(jobs) != 1:
        raise ValueError("presentation requires exactly one deterministic job per fixture")
    job = jobs[0]
    observed = {"name": case["name"], "report_id": expected["input"]["report_id"],
                "job_id": job["job_id"], "state": job["state"], "verified": False}
    if job["state"] != "succeeded":
        return observed
    version = job["analysis_version"]
    publication = api.request(f"/v1/reports/{ident}/analyses/{version}")
    result = AnalysisResult.model_validate(publication["result"])
    request = validate_input(expected["input"])
    reference = request.model_dump(mode="json", exclude={"narrative", "schema_version"})
    if (result.input.model_dump(mode="json") != reference
            or publication["job_id"] != job["job_id"]
            or publication["analysis_version"] != version or result.execution_id != version):
        raise ValueError("presentation analysis identity differs from source or job")
    if (result.inference_config.get("provider") != "hazard_synthetic"
            or result.inference_config.get("model") != PROFILE):
        raise ValueError("presentation result must explicitly identify the deterministic synthetic provider")
    if result.status != case["expected_status"]:
        raise ValueError("presentation result differs from predeclared scenario")
    if result.status == "completed":
        validation = validate_proposal(request, result.published)
        if not validation.valid or result.published.classification.label != "Aircraft":
            raise ValueError("presentation publication has invalid classification or literal evidence")
    elif "ambiguous" not in result.review_reasons or "synthetic_profile" not in result.review_reasons:
        raise ValueError("presentation ambiguity was not preserved")
    reviews = api.request(f"/v1/reports/{ident}/analyses/{version}/reviews")["items"]
    observed.update({"analysis_version": version, "status": result.status,
                     "review_reasons": result.review_reasons, "review_count": len(reviews),
                     "original_result_sha256": hashlib.sha256(json.dumps(
                         publication["result"], sort_keys=True, ensure_ascii=False,
                     ).encode("utf-8")).hexdigest(),
                     "verified": not require_reviews or bool(reviews)})
    return observed


def verify(api, require_reviews=False):
    observed = [inspect_case(api, case, require_reviews) for case in fixture()["cases"]]
    overview = api.request("/v1/overview")
    operations = api.request("/v1/ai-operations?profile_id=" + PROFILE)
    processing_verified = all(case["verified"] for case in observed)
    if processing_verified:
        totals = overview["totals"]
        outcomes = operations["job_reliability"]["outcomes"]
        processing_verified = (totals["total_reports"] >= 2 and totals["completed_analyses"] >= 1
                               and totals["review_required_analyses"] >= 1
                               and outcomes["completed"] >= 1 and outcomes["review_required"] >= 1
                               and operations["inference_summary"]["settled_calls"] >= 1)
        if require_reviews:
            processing_verified = processing_verified and totals["reviewed_analyses_count"] >= 2
    return {"scope": "synthetic-presentation-only", "verified": processing_verified,
            "operational_approval": False, "real_inference": False,
            "specialist_quality_assessed": False, "review_records_required": require_reviews,
            "aggregate_scope": "Entire local database; case checks are limited to the two fixture identities",
            "cases": observed, "overview": overview, "ai_operations": operations}


def wait_for_verification(api, require_reviews, seconds):
    deadline = time.monotonic() + seconds
    while True:
        result = verify(api, require_reviews)
        if result["verified"] or time.monotonic() >= deadline:
            return result
        time.sleep(min(0.2, max(0, deadline - time.monotonic())))


def fixture():
    narratives = [
        ("completed", "99006001", "SINTÉTICO — demonstração de regra determinística: a inspeção encontrou um fecho solto."),
        ("ambiguous", "99006002", "SINTÉTICO — demonstração de ambiguidade: a anotação menciona uma divergência, sem descrever o problema principal."),
    ]
    cases = []
    for name, acn, narrative in narratives:
        report_id = "phase6-demo-" + name
        cases.append({
            "name": name,
            "expected_status": "completed" if name == "completed" else "review_required",
            "import": {
                "acn": acn, "source_revision": VERSION,
                "input": make_input(report_id, report_id + "-group", VERSION, narrative).model_dump(mode="json"),
            },
        })
    return {
        "schema_version": "presentation-fixture.v1", "synthetic": True,
        "source": "Original fictional narratives authored for the Hazard presentation",
        "conditions_of_use": "Use and modification permitted for Hazard demonstrations and tests; fictional ACNs, not ASRS records; never mix with research evaluation or operational reports.",
        "real_inference": False, "operational_approval": False,
        "profile_id": PROFILE, "source_revision": VERSION, "cases": cases,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(prog="hazard-presentation")
    parser.add_argument("command", choices=["fixture", "prepare", "verify"])
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--require-reviews", action="store_true")
    parser.add_argument("--wait-seconds", type=float, default=0)
    arguments = parser.parse_args(argv)
    if not isfinite(arguments.wait_seconds) or not 0 <= arguments.wait_seconds <= 60:
        parser.error("wait seconds must be finite and between 0 and 60")
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        if arguments.command == "fixture":
            result = fixture()
        elif arguments.command == "prepare":
            result = prepare(LocalAPI(arguments.base_url))
        else:
            result = wait_for_verification(LocalAPI(arguments.base_url), arguments.require_reviews, arguments.wait_seconds)
    except (ValueError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("verified", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
