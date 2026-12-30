import argparse
import hashlib
import sys
from pathlib import Path

from hazard_ops.cli import source_hashes, write_json
from hazard_ops.demo import demo_run
from hazard_ops.evaluation import evaluate
from hazard_ops.finops import RateCard
from hazard_ops.telemetry import summarize
from hazard_worker.contracts import make_input


EXPECTED_STATUSES = {
    "demo-completed": "completed",
    "demo-review": "review_required",
    "demo-failure": "technical_failure",
}


def release_requests():
    return [
        make_input("demo-completed", "demo-g1", "demo.v1", "Panel was loose."),
        make_input("demo-review", "demo-g2", "demo.v1", "The primary problem is unclear."),
        make_input("demo-failure", "demo-g3", "demo.v1", "Synthetic provider failure."),
    ]


def assess_release(funded_results, blocked_results):
    requests = release_requests()
    labels = {request.report_id: "Aircraft" for request in requests}
    checks = {}
    evaluations = {}
    telemetry = {}
    for name, results in (("funded", funded_results), ("blocked", blocked_results)):
        try:
            evaluations[name] = evaluate(requests, results, labels)
            checks[f"{name}_valid_identity_and_literal_evidence"] = True
        except (ValueError, TypeError, KeyError):
            checks[f"{name}_valid_identity_and_literal_evidence"] = False
        try:
            telemetry[name] = summarize(results)
            checks[f"{name}_valid_telemetry"] = True
        except (ValueError, TypeError, KeyError):
            checks[f"{name}_valid_telemetry"] = False
    indexed = {result.input.report_id: result for result in funded_results}
    for identifier, status in EXPECTED_STATUSES.items():
        checks[identifier] = identifier in indexed and indexed[identifier].status == status
    for name in ("funded", "blocked"):
        checks[f"{name}_complete"] = evaluations.get(name, {}).get("status") == "complete"
    events = [event for execution in telemetry.get("blocked", {}).get("executions", [])
              for event in execution["events"]]
    checks["zero_budget_no_provider_calls"] = not any(event["provider_call"] for event in events)
    checks["zero_budget_routes_to_review"] = len(blocked_results) == len(requests) and all(
        result.status == "review_required" and result.published is None
        and result.review_reasons == ["budget_exhausted"] for result in blocked_results
    )
    checks["zero_budget_blocks_every_request"] = sum(event["budget_blocked"] for event in events) == len(requests)
    return {
        "schema_version": "hazard-release-check.v1",
        "policy_version": "synthetic-demo.v1",
        "scope": "synthetic-demo-only",
        "operational_approval": False,
        "decision": "pass" if all(checks.values()) else "block",
        "checks": checks,
        "evaluations": evaluations,
    }


def run_release_checks(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    requests = release_requests()
    rates = RateCard("USD", "fictional-demo.v1", "1", "2")
    funded, funded_summary = demo_run(requests, "0.0001", rates)
    blocked, blocked_summary = demo_run(requests, "0", rates)
    artifacts = {
        "requests.json": [request.model_dump(mode="json") for request in requests],
        "funded-results.json": [result.model_dump(mode="json") for result in funded],
        "blocked-results.json": [result.model_dump(mode="json") for result in blocked],
        "funded-summary.json": funded_summary,
        "blocked-summary.json": blocked_summary,
    }
    for filename, content in artifacts.items():
        write_json(directory / filename, content)
    report = assess_release(funded, blocked)
    report["source_files_sha256"] = source_hashes()
    report["artifact_files_sha256"] = {
        filename: hashlib.sha256((directory / filename).read_bytes()).hexdigest()
        for filename in artifacts
    }
    write_json(directory / "release.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline technical checks for the synthetic Hazard demo")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = run_release_checks(args.output)
    except (ValueError, TypeError, KeyError, OSError) as error:
        print(f"Release checks failed ({type(error).__name__}); use a new output directory.", file=sys.stderr)
        return 1
    print(f"Synthetic demo release: {report['decision']}; operational approval: false")
    return 0 if report["decision"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
