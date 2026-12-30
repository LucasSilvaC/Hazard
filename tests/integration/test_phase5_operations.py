import pytest
from test_phase4 import enqueue, report, request, validate_response

pytest_plugins = ["test_phase4"]

TAXONOMY = [
    "Human Factors", "Aircraft", "Procedure", "Company Policy", "Documentation",
    "Parts and Tools", "Other Operations",
]


def operations(runtime, path):
    status, payload = request(runtime.base, path)
    assert status == 200, payload
    validate_response(path.split("?")[0], "get", status, payload)
    return payload


def test_operations_empty_database_and_query_validation(runtime):
    overview = operations(runtime, "/v1/overview?days=7")
    assert overview["window_days"] == 7
    assert set(overview["totals"].values()) == {0}
    assert [row["label"] for row in overview["taxonomy_distribution"]] == TAXONOMY
    assert all(row["engine_count"] == row["human_corrected_count"] == 0
               for row in overview["taxonomy_distribution"])
    assert overview["review_decisions"] == {"approved": 0, "corrected": 0, "rejected": 0}
    days = overview["daily_series"]
    assert len(days) == 7
    assert [row["date"] for row in days] == sorted(row["date"] for row in days)
    assert all(sum(count for key, count in row.items() if key != "date") == 0 for row in days)
    assert len(operations(runtime, "/v1/overview")["daily_series"]) == 30

    ai = operations(runtime, "/v1/ai-operations")
    assert ai["profile_id"] is None
    assert ai["available_profiles"] == ["deterministic.v1"]
    assert ai["inference_summary"]["cost_per_completed_analysis"] is None
    assert ai["job_reliability"]["retry_rate"] == 0
    assert ai["job_reliability"]["top_errors"] == []
    assert ai["engine_versions"] == []
    absent = operations(runtime, "/v1/ai-operations?profile_id=absent")
    assert absent["budgets"] == []
    assert absent["engine_versions"] == []
    assert absent["inference_summary"]["currency"] is None
    assert absent["inference_summary"]["total_calls"] == 0
    for query in ("days=0", "days=366", "days=1.5", "days=invalid"):
        assert request(runtime.base, "/v1/overview?" + query)[0] == 400
    for query in ("profile_id=%00", "profile_id=%ff"):
        assert request(runtime.base, "/v1/ai-operations?" + query)[0] == 400


def test_overview_counts_original_analysis_and_append_only_reviews(runtime):
    first = enqueue(runtime, report("1234500"))
    second = enqueue(runtime, report("1234501", narrative="A comunicação permaneceu ambígua."))
    runtime.db.execute(
        "UPDATE jobs SET created_at = date_trunc('day', clock_timestamp() AT TIME ZONE 'UTC') "
        "AT TIME ZONE 'UTC' - interval '8 days' WHERE job_id = %s", (first["job_id"],),
    )
    runtime.run_worker()
    runtime.run_worker()
    completed = runtime.job(first["job_id"])
    forwarded = runtime.job(second["job_id"])
    assert completed["state"] == forwarded["state"] == "succeeded"
    original = runtime.db.execute(
        "SELECT result FROM analyses WHERE analysis_version = %s", (completed["analysis_version"],),
    ).fetchone()[0]
    version = completed["analysis_version"]
    path = f"/v1/reports/{completed['report_id']}/analyses/{version}/reviews"
    for decision, label in (("approved", None), ("corrected", "Procedure"), ("rejected", None)):
        status, review = request(runtime.base, path, {
            "decision": decision, "corrected_label": label,
            "justification": "Revisão técnica registrada com ação e evidência.",
            "reviewer_id": "phase5.integration",
        })
        assert status == 201, review
        assert review["justification"] == "Revisão técnica registrada com ação e evidência."
    overview = operations(runtime, "/v1/overview?days=7")
    assert overview["totals"] == {
        "total_reports": 2, "total_narratives": 2, "total_analyses": 2,
        "completed_analyses": 1, "review_required_analyses": 1,
        "pending_review_count": 1, "reviewed_analyses_count": 1,
        "active_jobs_count": 0, "failed_jobs_count": 0,
    }
    assert overview["review_decisions"] == {"approved": 1, "corrected": 1, "rejected": 1}
    taxonomy = {row["label"]: row for row in overview["taxonomy_distribution"]}
    assert taxonomy["Aircraft"]["engine_count"] == 1
    assert taxonomy["Procedure"]["human_corrected_count"] == 1
    assert sum(row["jobs_created"] for row in overview["daily_series"]) == 1
    assert sum(row["completed_analyses"] for row in overview["daily_series"]) == 1
    assert sum(row["review_required_analyses"] for row in overview["daily_series"]) == 1
    assert sum(row["human_reviews"] for row in overview["daily_series"]) == 3
    assert runtime.db.execute(
        "SELECT result FROM analyses WHERE analysis_version = %s", (version,),
    ).fetchone()[0] == original

    ai = operations(runtime, "/v1/ai-operations?profile_id=deterministic.v1")
    calls, spent, caches = runtime.db.execute(
        "SELECT (SELECT count(*) FROM inference_calls WHERE status = 'settled'), "
        "(SELECT spent FROM inference_budgets WHERE profile_id = 'deterministic.v1'), "
        "(SELECT count(*) FROM inference_cache)",
    ).fetchone()
    assert calls > 0 and spent > 0 and caches > 0
    summary = ai["inference_summary"]
    assert summary["settled_calls"] == calls
    assert summary["cache_entries"] == caches
    assert summary["completed_analyses"] == 1
    assert summary["total_spent"] == pytest.approx(float(spent))
    assert summary["cost_per_completed_analysis"] == pytest.approx(float(spent))
    assert ai["job_reliability"]["outcomes"]["completed"] == 1
    assert ai["job_reliability"]["outcomes"]["review_required"] == 1
    assert sum(row["total_count"] for row in ai["engine_versions"]) == 2
    assert all(row["graph_version"] == original["graph_version"]
               and row["prompt_version"] == original["prompt_version"]
               for row in ai["engine_versions"])


def test_ai_operations_filters_held_calls_and_mixed_currencies(runtime):
    enqueue(runtime, report())
    runtime.run_worker()
    runtime.db.execute(
        "INSERT INTO analysis_profiles VALUES ('brl.v1', 3, 30, 0)",
    )
    runtime.db.execute(
        "INSERT INTO inference_budgets (profile_id, currency, budget_limit, per_call_cap, "
        "input_per_million, output_per_million, rate_card_version, spent, held, overrun) "
        "VALUES ('brl.v1', 'BRL', 2, 1, 0, 0, 'test.v1', 1, 2.5, true)",
    )
    payload = report("1234599")
    assert request(runtime.base, "/v1/imports/asrs", payload)[0] == 201
    status, job = request(runtime.base, "/v1/reports/asrs-1234599/analysis-jobs", {
        "narrative_version": "export.v1", "profile_id": "brl.v1",
    })
    assert status == 202
    runtime.db.execute("SELECT * FROM claim_job('brl.v1')").fetchone()
    runtime.db.execute(
        "INSERT INTO inference_calls (profile_id, job_id, attempt_no, attempt_lease_expires_at, "
        "cache_key, status, reservation_cap) SELECT 'brl.v1', job_id, 1, lease_expires_at, "
        "repeat('e', 64), 'unknown', 2.5 FROM jobs WHERE job_id = %s", (job["job_id"],),
    )
    filtered = operations(runtime, "/v1/ai-operations?profile_id=brl.v1")
    assert filtered["profile_id"] == "brl.v1"
    assert filtered["available_profiles"] == ["brl.v1", "deterministic.v1"]
    budget = filtered["budgets"][0]
    assert budget["currency"] == "BRL"
    assert budget["remaining"] == 0
    assert budget["overrun"] is True
    summary = filtered["inference_summary"]
    assert summary["currency"] == "BRL"
    assert summary["unknown_calls"] == summary["total_calls"] == 1
    assert summary["settled_calls"] == summary["cache_entries"] == 0
    assert summary["total_held"] == 2.5
    assert summary["cost_per_completed_analysis"] is None
    assert filtered["job_reliability"]["states"]["running"] == 1
    assert filtered["engine_versions"] == []
    combined = operations(runtime, "/v1/ai-operations")
    assert len(combined["budgets"]) == 2
    assert combined["inference_summary"]["currency"] is None
    assert combined["inference_summary"]["completed_analyses"] == 1
    assert combined["inference_summary"]["cost_per_completed_analysis"] is None


def test_ai_operations_retry_rate_and_terminal_error_codes(runtime):
    first = enqueue(runtime, report("1234500"))
    runtime.db.execute("SELECT * FROM claim_job('deterministic.v1')").fetchone()
    assert runtime.db.execute(
        "SELECT finish_job(%s, 1, NULL, 'provider_unavailable', true)", (first["job_id"],),
    ).fetchone() == (True,)
    runtime.db.execute("UPDATE jobs SET available_at = clock_timestamp() WHERE job_id = %s",
                       (first["job_id"],))
    runtime.run_worker()
    second = enqueue(runtime, report("1234501"))
    runtime.db.execute("SELECT * FROM claim_job('deterministic.v1')").fetchone()
    assert runtime.db.execute(
        "SELECT finish_job(%s, 1, NULL, 'invalid_model_response', false)", (second["job_id"],),
    ).fetchone() == (True,)
    reliability = operations(runtime, "/v1/ai-operations")["job_reliability"]
    assert reliability["total_jobs"] == 2
    assert reliability["total_attempts"] == 3
    assert reliability["retried_jobs"] == 1
    assert reliability["retry_rate"] == 0.5
    assert reliability["states"] == {"queued": 0, "running": 0, "succeeded": 1, "failed": 1}
    assert reliability["outcomes"] == {
        "completed": 1, "review_required": 0, "retryable_error": 1,
        "terminal_error": 1, "lease_expired": 0,
    }
    assert reliability["top_errors"] == [{"error_code": "invalid_model_response", "count": 1}]
