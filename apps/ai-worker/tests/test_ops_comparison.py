import pytest

from hazard_ops.comparison import compare


def run(name, cohort="a" * 64):
    return {"name": name, "evaluation": {
        "cohort_sha256": cohort, "expected": 2, "submitted": 1,
        "classes": ["Aircraft"], "status": "partial", "coverage": 0.5,
        "metrics": {"accuracy": 0.5}, "status_counts": {"completed": 1, "missing": 1},
        "execution_ids": ["execution-1"],
    }}


def test_comparison_preserves_missing_cost_and_partial_status_without_inventing_winner():
    report = compare([run("fixed"), run("budgeted")])
    assert report["expected"] == 2
    assert report["runs"][0]["status"] == "partial"
    assert report["runs"][0]["cost"]["amount"] is None
    assert "winner" not in report


def test_different_reference_cohorts_are_not_compared():
    with pytest.raises(ValueError, match="identical"):
        compare([run("fixed"), run("budgeted", "b" * 64)])


def test_telemetry_from_another_execution_is_rejected():
    candidate = run("fixed")
    candidate["telemetry"] = {"schema_version": "hazard-telemetry.v1", "executions": [{"execution_id": "wrong"}]}
    with pytest.raises(ValueError, match="executions"):
        compare([candidate])


def test_telemetry_from_another_configuration_is_rejected_even_with_same_execution_ids():
    candidate = run("fixed")
    candidate["evaluation"]["configuration_sha256"] = "a" * 64
    candidate["telemetry"] = {"schema_version": "hazard-telemetry.v1", "executions": [
        {"execution_id": "execution-1", "configuration_sha256": "b" * 64, "status": "completed"}],
        "counts": {"completed": 1}, "latency": {}, "usage": {}}
    with pytest.raises(ValueError, match="configuration"):
        compare([candidate])
