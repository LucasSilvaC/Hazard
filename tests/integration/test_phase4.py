"""Exercise the Go API and Python workers against a fresh PostgreSQL schema."""

import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen
from uuid import uuid4

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[2]
WORKER = ROOT / "apps" / "ai-worker"
OPENAPI = ROOT / "contracts" / "openapi" / "hazard.v1.json"
WORKER_SCRIPT = """
import os
import sys
import time
from pathlib import Path
from hazard_queue.runner import build_runner

stage, ready, release, crash = sys.argv[1:]

def on_stage(current):
    if current != stage:
        return
    Path(ready).touch()
    if crash == "yes":
        os._exit(86)
    if release:
        deadline = time.monotonic() + 40
        while not Path(release).exists():
            if time.monotonic() >= deadline:
                raise SystemExit("integration test did not release the worker")
            time.sleep(0.02)

build_runner(
    os.environ["HAZARD_DATABASE_URL"],
    failpoint=on_stage,
    before_provider_call=lambda *_: on_stage("before_provider_call"),
).run_once()
"""


def wait_until(predicate, *, timeout=25):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.05)
    pytest.fail("condition did not become true before the deadline")


def request(base, path, payload=None):
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    try:
        response = urlopen(Request(base + path, data=body, headers={
            "Content-Type": "application/json",
        }), timeout=5)
    except HTTPError as error:
        response = error
    with response:
        return response.status, json.load(response)


@lru_cache(maxsize=1)
def schema_registry():
    registry = Registry()
    for schema_path in (ROOT / "contracts" / "schemas").glob("*.json"):
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        resource = Resource.from_contents(schema)
        registry = registry.with_resources([
            (schema["$id"], resource),
            (schema_path.as_uri(), resource),
        ])
    return registry


def validate_response(path, method, status, payload):
    document = json.loads(OPENAPI.read_text(encoding="utf-8"))
    response = document["paths"][path][method]["responses"][str(status)]
    schema = response["content"]["application/json"]["schema"]
    document["$schema"] = Draft202012Validator.META_SCHEMA["$id"]
    document["$id"] = OPENAPI.as_uri()
    registry = schema_registry().with_resource(OPENAPI.as_uri(), Resource.from_contents(document))
    Draft202012Validator({"$ref": OPENAPI.as_uri() + schema["$ref"]},
                         registry=registry, format_checker=FormatChecker()).validate(payload)


def report(acn="1234567", version="export.v1", narrative="A inspeção encontrou um fecho solto."):
    return {
        "acn": acn,
        "source_revision": version,
        "input": {
            "schema_version": "analysis-input.v1",
            "report_id": "asrs-" + acn,
            "group_id": "group-" + acn,
            "narrative_version": version,
            "narrative_sha256": hashlib.sha256(narrative.encode("utf-8")).hexdigest(),
            "narrative": narrative,
        },
    }


def enqueue(runtime, payload):
    base = runtime.base
    assert request(base, "/v1/imports/asrs", payload)[0] == 201
    ident = payload["input"]["report_id"]
    status, job = request(base, f"/v1/reports/{ident}/analysis-jobs", {
        "narrative_version": payload["input"]["narrative_version"],
        "profile_id": "deterministic.v1",
    })
    assert status == 202, job
    validate_response("/v1/reports/{report_id}/analysis-jobs", "post", status, job)
    return job


class Runtime:
    def __init__(self, base, env, db, workdir):
        self.base = base
        self.env = env
        self.db = db
        self.workdir = workdir

    def job(self, job_id):
        status, result = request(self.base, f"/v1/analysis-jobs/{job_id}")
        assert status == 200, result
        validate_response("/v1/analysis-jobs/{job_id}", "get", status, result)
        return result

    def run_worker(self):
        subprocess.run([sys.executable, "-m", "hazard_queue", "--once"], cwd=WORKER,
                       env=self.env, timeout=30, check=True)

    @contextmanager
    def worker(self, stage, *, crash=False):
        ready = self.workdir / f"{uuid4().hex}.ready"
        release = ready.with_suffix(".release")
        process = subprocess.Popen(
            [sys.executable, "-c", WORKER_SCRIPT, stage, str(ready), str(release),
             "yes" if crash else "no"], cwd=WORKER, env=self.env,
        )
        try:
            def reached_stage():
                assert ready.exists() or process.poll() is None, process.returncode
                return ready.exists()

            wait_until(reached_stage)
            yield process, release
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=10)

    def expire(self, job_id):
        result = self.db.execute(
            "UPDATE jobs SET lease_expires_at = clock_timestamp() - interval '1 second' "
            "WHERE job_id = %s AND state = 'running'", (job_id,),
        )
        assert result.rowcount == 1


@pytest.fixture(scope="session")
def integration_dsn():
    dsn = os.environ.get("HAZARD_TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("set HAZARD_TEST_DATABASE_URL to a disposable PostgreSQL instance")
    return dsn


@pytest.fixture(scope="session")
def api_binary(integration_dsn, tmp_path_factory):
    binary = tmp_path_factory.mktemp("hazard-api") / ("api.exe" if os.name == "nt" else "api")
    subprocess.run(["go", "build", "-o", str(binary), "."], cwd=ROOT / "apps" / "api",
                   timeout=120, check=True)
    return binary


@pytest.fixture
def runtime(integration_dsn, api_binary, tmp_path):
    import psycopg
    from psycopg import sql

    schema = "hazard_test_" + uuid4().hex
    uri = urlsplit(integration_dsn)
    assert uri.scheme in {"postgresql", "postgres"}, "use a PostgreSQL connection URI"
    scoped_dsn = urlunsplit(uri._replace(query=urlencode(
        parse_qsl(uri.query) + [("options", f"-csearch_path={schema}")],
    )))
    with psycopg.connect(integration_dsn, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            with psycopg.connect(scoped_dsn, autocommit=True) as db:
                for migration in sorted((ROOT / "infra" / "database").glob("*.sql")):
                    db.execute(migration.read_text(encoding="utf-8"), prepare=False)
                with socket.socket() as address:
                    address.bind(("127.0.0.1", 0))
                    port = address.getsockname()[1]
                base = f"http://127.0.0.1:{port}"
                env = os.environ | {"HAZARD_DATABASE_URL": scoped_dsn,
                                    "HAZARD_API_ADDR": f"127.0.0.1:{port}",
                                    "HAZARD_WORKER_PROFILE": "deterministic.v1"}
                log_path = tmp_path / "api.log"
                with log_path.open("w", encoding="utf-8") as log:
                    api = subprocess.Popen([str(api_binary)], env=env, stdout=log, stderr=log)
                    try:
                        def ready():
                            assert api.poll() is None, log_path.read_text(encoding="utf-8")
                            try:
                                return request(base, "/healthz")[0] == 200
                            except URLError:
                                return False

                        wait_until(ready)
                        yield Runtime(base, env, db, tmp_path)
                    finally:
                        if api.poll() is None:
                            api.terminate()
                            api.wait(timeout=10)
        finally:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def test_import_schedule_and_query_immutable_versions(runtime):
    first = report()
    ident = first["input"]["report_id"]
    with ThreadPoolExecutor(2) as pool:
        imported = list(pool.map(lambda _: request(runtime.base, "/v1/imports/asrs", first), range(2)))
    assert sorted(status for status, _ in imported) == [200, 201]
    assert imported[0][1] == imported[1][1]
    validate_response("/v1/imports/asrs", "post", imported[0][0], imported[0][1])
    assert request(runtime.base, "/v1/imports/asrs", report(narrative="Different."))[0] == 409
    assert request(runtime.base, "/v1/imports/asrs", first | {"acn": "7654321"})[0] == 409
    schedule_path = f"/v1/reports/{ident}/analysis-jobs"
    schedule = {"narrative_version": "export.v1", "profile_id": "deterministic.v1"}
    with ThreadPoolExecutor(2) as pool:
        scheduled = list(pool.map(lambda _: request(runtime.base, schedule_path, schedule), range(2)))
    assert sorted(status for status, _ in scheduled) == [200, 202]
    job_id = scheduled[0][1]["job_id"]
    assert scheduled[1][1]["job_id"] == job_id

    second_input = report(version="export.v2", narrative="A segunda inspeção confirmou a anotação.")
    second = enqueue(runtime, second_input)
    runtime.run_worker()
    runtime.run_worker()
    assert request(runtime.base, schedule_path, schedule)[1]["job_id"] == job_id

    originals = []
    for jid, original in [(job_id, first), (second["job_id"], second_input)]:
        job = runtime.job(jid)
        assert job["state"] == "succeeded"
        version = job["analysis_version"]
        status, publication = request(runtime.base, f"/v1/reports/{ident}/analyses/{version}")
        assert status == 200
        validate_response("/v1/reports/{report_id}/analyses/{analysis_version}", "get", status, publication)
        assert publication["job_id"] == jid
        assert publication["result"]["execution_id"] == version
        expected_status = "completed" if jid == job_id else "review_required"
        assert publication["result"]["status"] == expected_status
        assert (publication["result"]["published"] is not None) == (jid == job_id)
        assert publication["result"]["input"]["narrative_sha256"] == original["input"]["narrative_sha256"]
        assert request(runtime.base, f"/v1/reports/unrelated/analyses/{version}")[0] == 404
        originals.append(publication)
    assert originals[0]["analysis_version"] != originals[1]["analysis_version"]
    assert runtime.db.execute("SELECT narrative FROM narratives WHERE report_id = %s "
                              "AND narrative_version = 'export.v1'", (ident,)).fetchone()[0] == first["input"]["narrative"]


def test_two_workers_reserve_different_jobs_while_both_are_active(runtime):
    jobs = [enqueue(runtime, report(str(acn))) for acn in (1234500, 1234501)]
    with (
        runtime.worker("before_provider_call") as (first, release_first),
        runtime.worker("before_provider_call") as (second, release_second),
    ):
        running = [runtime.job(job["job_id"]) for job in jobs]
        assert all(job["state"] == "running" and job["attempt_count"] == 1 for job in running)
        runtime.run_worker()
        assert [runtime.job(job["job_id"]) for job in jobs] == running
        release_first.touch()
        release_second.touch()
        assert first.wait(timeout=20) == second.wait(timeout=20) == 0
    assert all(runtime.job(job["job_id"])["state"] == "succeeded" for job in jobs)


def test_claim_skips_a_job_locked_by_another_transaction(runtime):
    import psycopg

    jobs = [enqueue(runtime, report(str(acn))) for acn in (1234500, 1234501)]
    claim = "SELECT job_id, attempt_no, payload FROM claim_job('deterministic.v1')"
    with (
        psycopg.connect(runtime.env["HAZARD_DATABASE_URL"]) as first,
        psycopg.connect(runtime.env["HAZARD_DATABASE_URL"]) as second,
    ):
        left = first.execute(claim).fetchone()
        second.execute("SET LOCAL statement_timeout = '2s'")
        right = second.execute(claim).fetchone()
        assert {str(left[0]), str(right[0])} == {job["job_id"] for job in jobs}
        for job_id, attempt, envelope in (left, right):
            assert attempt == 1
            assert envelope["job_id"] == str(job_id)
            Draft202012Validator({"$ref": "urn:hazard:analysis-job.v1"}, registry=schema_registry(),
                                 format_checker=FormatChecker()).validate(envelope)
    assert runtime.db.execute(claim).fetchone() is None


def test_expired_worker_cannot_publish_and_recovery_reuses_confirmed_cache(runtime):
    job_id = enqueue(runtime, report())["job_id"]
    with runtime.worker("after_cache_confirmation_before_finish") as (stale, release):
        assert runtime.job(job_id)["state"] == "running"
        runtime.expire(job_id)
        release.touch()
        assert stale.wait(timeout=20) == 0
    assert runtime.job(job_id)["analysis_version"] is None
    runtime.run_worker()
    recovered = runtime.job(job_id)
    assert recovered["state"] == "succeeded"
    assert recovered["attempt_count"] == 2
    status, publication = request(runtime.base, f"/v1/reports/{recovered['report_id']}"
                                  f"/analyses/{recovered['analysis_version']}")
    assert status == 200
    assert any(attempt.get("usage", {}).get("cache_hit") for attempt in publication["result"]["attempts"])
    assert runtime.db.execute("SELECT count(*) FROM inference_calls WHERE job_id = %s AND status = 'settled'",
                              (job_id,)).fetchone() == (1,)
    assert runtime.db.execute("SELECT held, spent FROM inference_budgets "
                              "WHERE profile_id = 'deterministic.v1'").fetchone() == (0, Decimal("0.002"))
    assert runtime.db.execute("SELECT finish_job(%s, 1, NULL, 'late_failure', false)",
                              (job_id,)).fetchone() == (False,)
    assert runtime.job(job_id) == recovered


def test_repeated_crashes_exhaust_the_attempt_limit(runtime):
    job_id = enqueue(runtime, report())["job_id"]
    for attempt in range(1, 4):
        with runtime.worker("after_cache_confirmation_before_finish", crash=True) as (worker, _):
            assert worker.wait(timeout=20) == 86
        assert runtime.job(job_id)["attempt_count"] == attempt
        runtime.expire(job_id)
    runtime.run_worker()
    exhausted = runtime.job(job_id)
    assert exhausted["state"] == "failed"
    assert exhausted["attempt_count"] == exhausted["max_attempts"] == 3
    assert exhausted["analysis_version"] is None


def test_provider_response_lost_on_crash_retains_unknown_reservation(runtime):
    job_id = enqueue(runtime, report())["job_id"]
    with runtime.worker("after_provider_response_before_settlement", crash=True) as (worker, _):
        assert worker.wait(timeout=20) == 86
    read_calls = (
        "SELECT status, reservation_cap, actual_cost FROM inference_calls WHERE job_id = %s"
    )
    state, cap, cost = runtime.db.execute(read_calls, (job_id,)).fetchone()
    assert state == "in_flight" and cap > 0 and cost is None
    runtime.expire(job_id)
    runtime.run_worker()
    assert runtime.db.execute(read_calls, (job_id,)).fetchall() == [("unknown", cap, None)]
    assert runtime.db.execute("SELECT held, spent FROM inference_budgets "
                              "WHERE profile_id = 'deterministic.v1'").fetchone() == (cap, 0)
    assert runtime.db.execute("SELECT count(*) FROM inference_cache").fetchone() == (0,)
    terminal = runtime.job(job_id)
    assert terminal["attempt_count"] == 2
    assert terminal["state"] == "failed"
    assert terminal["analysis_version"] is None


def test_retryable_failure_is_delayed_then_recovered(runtime):
    job_id = enqueue(runtime, report())["job_id"]
    assert runtime.db.execute(
        "SELECT job_id FROM claim_job('deterministic.v1') WHERE job_id = %s", (job_id,),
    ).fetchone() is not None
    assert runtime.db.execute(
        "SELECT finish_job(%s, 1, NULL, 'provider_unavailable', true)", (job_id,),
    ).fetchone() == (True,)
    queued = runtime.job(job_id)
    assert queued["state"] == "queued"
    assert queued["available_at"] > queued["updated_at"]
    assert queued["last_error"] == "provider_unavailable"
    runtime.db.execute("UPDATE jobs SET available_at = clock_timestamp() WHERE job_id = %s", (job_id,))
    runtime.run_worker()
    recovered = runtime.job(job_id)
    assert recovered["state"] == "succeeded"
    assert recovered["attempt_count"] == 2
    assert recovered["last_error"] is None


@pytest.mark.skipif(os.environ.get("HAZARD_TEST_ASRS_DEVELOPMENT") != "1",
                    reason="requires a prepared local ASRS corpus")
def test_imports_a_prepared_asrs_development_report(runtime):
    datasets = ROOT / "evaluation" / "datasets"
    manifest = json.loads((datasets / "asrs-maintenance-v1.json").read_text(encoding="utf-8"))
    assignment = next(item for item in manifest["assignments"] if item["split"] == "development")
    source = manifest["source_clean"]
    with (datasets / source["path"]).open("rb") as file:
        assert hashlib.file_digest(file, "sha256").hexdigest() == source["sha256"]
        file.seek(0)
        acn = assignment["accession_number"]
        pattern = re.compile(rb'"accession_number"\s*:\s*"' + re.escape(acn.encode()) + rb'"')
        row = next(json.loads(line) for line in file if pattern.search(line))
    assert row["accession_number"] == acn
    version = f"{manifest['name']}:clean-sha256:{source['sha256']}"
    payload = report(acn, version, row["narrative"])
    payload["source_revision"] = manifest["source_manifest_sha256"]
    payload["input"].update(report_id=acn, group_id=assignment["group_id"])
    job = enqueue(runtime, payload)
    runtime.run_worker()
    job = runtime.job(job["job_id"])
    assert job["state"] == "succeeded"
    status, published = request(runtime.base, f"/v1/reports/{acn}/analyses/{job['analysis_version']}")
    assert status == 200
    assert published["result"]["input"]["narrative_sha256"] == payload["input"]["narrative_sha256"]
