import json

from hazard_ops.evaluation import prepare_reviews
from hazard_ops.judge import prepare_judge_tasks
from hazard_worker.contracts import make_input
from test_ops_telemetry import sample_result


def test_judge_task_excludes_credentials_raw_attempts_and_hidden_reference_labels():
    result = sample_result()
    request = make_input("case-1", "group-1", "v1", "PRIVATE_NARRATIVE")
    forms = prepare_reviews([request], [result])
    tasks = prepare_judge_tasks(forms)
    assert len(tasks) == 1
    assert tasks[0]["review_id"] == forms[0]["review_id"]
    encoded = json.dumps(tasks)
    assert "PRIVATE_NARRATIVE" in encoded
    assert "SECRET_KEY" not in encoded
    assert "PRIVATE_RESPONSE" not in encoded
    assert tasks[0]["data"]["retrieved_narratives"] is None
    assert tasks[0]["required_not_assessable"] == ["relevance", "fidelity", "support"]
