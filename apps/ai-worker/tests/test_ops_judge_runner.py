from copy import deepcopy
import json

import pytest

from hazard_ops.evaluation import prepare_reviews
from hazard_worker.contracts import make_input
from hazard_worker.corpus import narrative_digest
from hazard_worker.inference import GenerationConfig
from hazard_worker.provider import OllamaTransport, ProviderError
from test_ops_evaluation import completed_result


def review_fixture():
    request = make_input("PRIVATE_REPORT", "PRIVATE_GROUP", "PRIVATE_VERSION", "Panel was loose.")
    result = completed_result(request)
    neighbor = {"report_id": "PRIVATE_NEIGHBOR", "group_id": "PRIVATE_NEIGHBOR_GROUP",
                "narrative_version": "PRIVATE_VERSION", "narrative": "Earlier panel report.",
                "narrative_sha256": narrative_digest("Earlier panel report.")}
    result.retrieval["cases"] = [{key: value for key, value in neighbor.items() if key != "narrative"}]
    return prepare_reviews([request], [result]), {request.report_id: [neighbor]}


def test_local_task_binds_analysis_and_verified_retrieved_narratives():
    from hazard_ops.judge_runner import prepare_local_tasks

    forms, neighbors = review_fixture()
    task = prepare_local_tasks(forms, neighbors)[0]
    assert task["schema_version"] == "hazard-judge-task.v2"
    assert task["review_id"] == forms[0]["review_id"]
    assert task["data"]["retrieved_narratives"] == ["Earlier panel report."]
    assert task["required_not_assessable"] == []
    changed = deepcopy(forms)
    changed[0]["analysis"]["published"]["classification"]["label"] = "Human Factors"
    assert prepare_local_tasks(changed, neighbors)[0]["task_sha256"] != task["task_sha256"]


@pytest.mark.parametrize("mutation", ["text", "group", "id", "missing"])
def test_local_task_refuses_unbound_retrieved_material(mutation):
    from hazard_ops.judge_runner import prepare_local_tasks

    forms, neighbors = review_fixture()
    neighbor = neighbors["PRIVATE_REPORT"][0]
    if mutation == "text":
        neighbor["narrative"] = "Altered report."
    elif mutation == "group":
        neighbor["group_id"] = "PRIVATE_GROUP"
    elif mutation == "id":
        neighbor["report_id"] = "OTHER"
    else:
        neighbors["PRIVATE_REPORT"] = []
    with pytest.raises(ValueError):
        prepare_local_tasks(forms, neighbors)


class JudgeTransport(OllamaTransport):
    def __init__(self, response):
        super().__init__()
        self.response = response
        self.payloads = []
        self.verifications = []

    def verify_model(self, model, digest):
        self.verifications.append((model, digest))

    def request(self, path, payload=None):
        assert path == "/api/chat"
        self.payloads.append(payload)
        return self.response


def test_judge_returns_bound_ratings_and_usage_without_model_identity_leakage():
    from hazard_ops.judge_runner import LocalJudge, prepare_local_tasks

    forms, neighbors = review_fixture()
    task = prepare_local_tasks(forms, neighbors)[0]
    raw = json.dumps({"fidelity": 2, "support": 1, "relevance": 0, "uncertainty": 2})
    transport = JudgeTransport({"done": True, "done_reason": "stop", "message": {"content": raw},
                                "prompt_eval_count": 100, "eval_count": 20})
    judge = LocalJudge(transport, {"model": "local-test", "digest": "a" * 64}, GenerationConfig())
    reply = judge.judge(task)
    assert reply["raw_content"] == raw
    assert reply["usage"] == {"prompt_eval_count": 100, "eval_count": 20}
    assert reply["elapsed_seconds"] >= 0
    assert [record["rating"] for record in reply["ratings"]] == [2, 1, 0, 2]
    assert all(record["review_id"] == forms[0]["review_id"] for record in reply["ratings"])
    assert all(record["rater_version"] == judge.rater_version for record in reply["ratings"])
    encoded = json.dumps(transport.payloads)
    assert "PRIVATE_" not in encoded
    assert "task_sha256" not in encoded
    assert "Earlier panel report." in encoded
    assert transport.verifications == [("local-test", "a" * 64)] * 2


def test_judge_rejects_numeric_ratings_when_material_is_unavailable():
    from hazard_ops.judge_runner import LocalJudge, prepare_local_tasks

    request = make_input("PRIVATE_REPORT", "PRIVATE_GROUP", "PRIVATE_VERSION", "Panel was loose.")
    forms = prepare_reviews([request], [completed_result(request)])
    task = prepare_local_tasks(forms, {})[0]
    raw = json.dumps(dict.fromkeys(("fidelity", "support", "relevance", "uncertainty"), 2))
    transport = JudgeTransport({"done": True, "done_reason": "stop", "message": {"content": raw},
                                "prompt_eval_count": 10, "eval_count": 5})
    judge = LocalJudge(transport, {"model": "local-test", "digest": "a" * 64}, GenerationConfig())
    with pytest.raises(ProviderError, match="invalid_judge_output") as raised:
        judge.judge(task)
    assert raised.value.raw_content == raw
    assert raised.value.usage == {"prompt_eval_count": 10, "eval_count": 5}


def test_judge_refuses_conflicting_duplicate_dimensions_and_preserves_usage():
    from hazard_ops.judge_runner import LocalJudge, prepare_local_tasks

    forms, neighbors = review_fixture()
    task = prepare_local_tasks(forms, neighbors)[0]
    raw = '{"fidelity":0,"fidelity":2,"support":2,"relevance":2,"uncertainty":2}'
    transport = JudgeTransport({"done": True, "done_reason": "stop", "message": {"content": raw},
                                "prompt_eval_count": 10, "eval_count": 5})
    judge = LocalJudge(transport, {"model": "local-test", "digest": "a" * 64}, GenerationConfig())
    with pytest.raises(ProviderError, match="invalid_judge_output") as raised:
        judge.judge(task)
    assert raised.value.raw_content == raw
    assert raised.value.usage == {"prompt_eval_count": 10, "eval_count": 5}


@pytest.mark.parametrize("raw,done,reason,code", [
    ("{", True, "stop", "invalid_judge_output"),
    ('{"fidelity":true,"support":2,"relevance":2,"uncertainty":2}', True, "stop", "invalid_judge_output"),
    ('{"fidelity":2}', True, "stop", "invalid_judge_output"),
    ("partial", True, "length", "output_limit"),
    ("partial", False, "stop", "incomplete_provider_response"),
])
def test_judge_failure_preserves_raw_output_and_observed_usage(raw, done, reason, code):
    from hazard_ops.judge_runner import LocalJudge, prepare_local_tasks

    forms, neighbors = review_fixture()
    task = prepare_local_tasks(forms, neighbors)[0]
    transport = JudgeTransport({"done": done, "done_reason": reason, "message": {"content": raw},
                                "prompt_eval_count": 10, "eval_count": 5})
    judge = LocalJudge(transport, {"model": "local-test", "digest": "a" * 64}, GenerationConfig())
    with pytest.raises(ProviderError, match=code) as raised:
        judge.judge(task)
    assert raised.value.raw_content == raw
    assert raised.value.usage == {"prompt_eval_count": 10, "eval_count": 5}


def test_altered_task_is_rejected_before_provider_call():
    from hazard_ops.judge_runner import LocalJudge, prepare_local_tasks

    forms, neighbors = review_fixture()
    task = prepare_local_tasks(forms, neighbors)[0]
    task["data"]["narrative"] = "Changed narrative."
    transport = JudgeTransport({})
    judge = LocalJudge(transport, {"model": "local-test", "digest": "a" * 64}, GenerationConfig())
    with pytest.raises(ValueError, match="binding"):
        judge.judge(task)
    assert transport.payloads == []
    assert transport.verifications == []


def test_judge_pin_failure_after_generation_preserves_observed_consumption():
    from hazard_ops.judge_runner import LocalJudge, prepare_local_tasks

    forms, neighbors = review_fixture()
    task = prepare_local_tasks(forms, neighbors)[0]
    raw = json.dumps(dict.fromkeys(("fidelity", "support", "relevance", "uncertainty"), 2))

    class ChangedModelTransport(JudgeTransport):
        def verify_model(self, model, digest):
            if self.payloads:
                raise ProviderError("model_digest_mismatch")
            super().verify_model(model, digest)

    transport = ChangedModelTransport({"done": True, "done_reason": "stop", "message": {"content": raw},
                                       "prompt_eval_count": 10, "eval_count": 5})
    judge = LocalJudge(transport, {"model": "local-test", "digest": "a" * 64}, GenerationConfig())
    with pytest.raises(ProviderError, match="model_digest_mismatch") as raised:
        judge.judge(task)
    assert raised.value.raw_content == raw
    assert raised.value.usage == {"prompt_eval_count": 10, "eval_count": 5}
