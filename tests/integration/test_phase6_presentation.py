import hashlib
import json
import subprocess
import sys

from test_phase4 import ROOT, WORKER, request

pytest_plugins = ["test_phase4"]


def presentation(runtime, *arguments):
    return subprocess.run(
        [sys.executable, "-m", "hazard_ops.presentation", *arguments, "--base-url", runtime.base],
        cwd=WORKER, env=runtime.env, capture_output=True, text=True, encoding="utf-8", timeout=20,
    )


def test_presentation_preparation_is_idempotent_and_does_not_simulate_human_reviews(runtime):
    first = presentation(runtime, "prepare")
    assert first.returncode == 0, first.stderr
    prepared = json.loads(first.stdout)
    second = presentation(runtime, "prepare")
    assert second.returncode == 0, second.stderr
    assert json.loads(second.stdout) == prepared
    assert prepared["reviews_created"] == 0
    assert prepared["real_inference"] is False
    status, overview = request(runtime.base, "/v1/overview")
    assert status == 200
    assert overview["totals"]["total_reports"] == 2
    assert overview["totals"]["active_jobs_count"] == 2
    assert overview["review_decisions"] == {"approved": 0, "corrected": 0, "rejected": 0}


def test_presentation_verifies_processing_and_append_only_review_flow(runtime):
    assert presentation(runtime, "prepare").returncode == 0
    pending = presentation(runtime, "verify")
    assert pending.returncode == 1
    assert json.loads(pending.stdout)["verified"] is False
    runtime.run_worker()
    runtime.run_worker()
    verified = presentation(runtime, "verify")
    assert verified.returncode == 0, verified.stderr + verified.stdout
    observed = json.loads(verified.stdout)
    assert [case["status"] for case in observed["cases"]] == ["completed", "review_required"]
    assert observed["operational_approval"] is False
    before_review = presentation(runtime, "verify", "--require-reviews")
    assert before_review.returncode == 1
    originals = {}
    for case in observed["cases"]:
        path = f"/v1/reports/{case['report_id']}/analyses/{case['analysis_version']}"
        originals[path] = request(runtime.base, path)[1]
        decision = "approved" if case["status"] == "completed" else "rejected"
        status, review = request(runtime.base, path + "/reviews", {
            "decision": decision, "corrected_label": None,
            "justification": "Simulação automatizada de registro de revisão; sem avaliação humana especializada.",
            "reviewer_id": "automation.presentation.integration",
        })
        assert status == 201, review
    after_review = presentation(runtime, "verify", "--require-reviews")
    assert after_review.returncode == 0, after_review.stderr + after_review.stdout
    completed = json.loads(after_review.stdout)
    assert completed["overview"]["totals"]["reviewed_analyses_count"] == 2
    assert completed["overview"]["totals"]["pending_review_count"] == 0
    assert completed["ai_operations"]["job_reliability"]["outcomes"]["completed"] == 1
    assert completed["ai_operations"]["job_reliability"]["outcomes"]["review_required"] == 1
    for path, original in originals.items():
        assert request(runtime.base, path)[1] == original
    repeated = presentation(runtime, "prepare")
    assert repeated.returncode == 0, repeated.stderr
    assert request(runtime.base, "/v1/overview")[1] == completed["overview"]
    assert request(runtime.base, "/v1/ai-operations?profile_id=deterministic.v1")[1] == completed["ai_operations"]


def test_presentation_refuses_conflicting_fixture_without_replacing_existing_narrative(runtime):
    payload = json.loads((ROOT / "apps/ai-worker/examples/presentation/completed.json").read_text(encoding="utf-8"))
    payload["input"]["narrative"] = "SINTÉTICO — narrativa preexistente de outro ensaio."
    payload["input"]["narrative_sha256"] = hashlib.sha256(payload["input"]["narrative"].encode()).hexdigest()
    assert request(runtime.base, "/v1/imports/asrs", payload)[0] == 201
    prepared = presentation(runtime, "prepare")
    assert prepared.returncode == 1
    assert "HTTP 409" in prepared.stderr
    detail = request(runtime.base, "/v1/incidents/phase6-demo-completed")[1]
    assert detail["narratives"][0]["narrative"] == payload["input"]["narrative"]
    totals = request(runtime.base, "/v1/overview")[1]["totals"]
    assert totals["total_reports"] == 1
    assert totals["active_jobs_count"] == 0
