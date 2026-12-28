import json

import pytest

from hazard_worker.contracts import make_input
from hazard_worker.graph import AnalysisEngine
from hazard_worker.inference import InferenceReply
from hazard_ops.telemetry import summarize


class Retriever:
    metadata = {"index_sha256": "b" * 64}

    def search(self, request, k=3):
        return []


class Client:
    metadata = {"provider": "synthetic", "api_key": "SECRET_KEY"}

    def generate(self, request, similar_cases, feedback=None):
        return InferenceReply({
            "schema_version": "analysis-proposal.v1", "report_id": request.report_id,
            "narrative_version": request.narrative_version,
            "narrative_sha256": request.narrative_sha256,
            "disposition": "ambiguous", "classification": None, "factors": [],
            "uncertainty_reasons": ["SENSITIVE_FREE_TEXT"],
        }, {"prompt_eval_count": 10, "eval_count": 5}, raw_content="PRIVATE_RESPONSE")


def sample_result():
    return AnalysisEngine(Client(), Retriever()).run(
        make_input("case-1", "group-1", "v1", "PRIVATE_NARRATIVE"))


def test_telemetry_counts_known_usage_without_exporting_narratives_or_credentials():
    report = summarize([sample_result()])
    assert report["counts"]["review_required"] == 1
    assert report["usage"]["input_tokens"] == 10
    assert report["usage"]["output_tokens"] == 5
    encoded = json.dumps(report)
    for secret in ("PRIVATE_NARRATIVE", "PRIVATE_RESPONSE", "SECRET_KEY", "SENSITIVE_FREE_TEXT"):
        assert secret not in encoded


def test_failed_attempt_without_usage_remains_visible_in_counts_and_unknown_usage():
    result = sample_result().model_dump()
    result["attempts"].insert(0, {"node": "infer", "outcome": "provider_error", "elapsed_seconds": 2})
    result["attempts"][2]["elapsed_seconds"] = 4
    report = summarize([result])
    assert report["calls"]["infer"] == 2
    assert report["inference_attempts_with_unknown_usage"] == 1
    assert report["usage"] == {"input_tokens": 10, "output_tokens": 5}
    assert report["latency"]["sum_seconds"] >= 6
    assert report["cost"]["amount"] is None


@pytest.mark.parametrize("usage", [{"eval_count": -1}, {"eval_count": True},
                                   {"eval_count": 3, "output_tokens": 4}])
def test_telemetry_rejects_invalid_or_conflicting_token_counts(usage):
    result = sample_result().model_dump()
    result["attempts"][1]["usage"] = usage
    with pytest.raises(ValueError, match="Token|Conflicting"):
        summarize([result])


def test_repeated_execution_is_rejected_instead_of_counted_twice():
    result = sample_result()
    with pytest.raises(ValueError, match="Duplicate"):
        summarize([result, result])


def test_telemetry_has_no_claim_of_latency_or_zero_cost_for_empty_run():
    report = summarize([])
    assert report["latency"]["p95_seconds"] is None
    assert report["cost"]["amount"] is None


def test_standard_provider_token_names_are_normalized_for_offline_costing():
    result = sample_result().model_dump()
    result["attempts"][1]["usage"] = {"prompt_tokens": 8, "completion_tokens": 3}
    report = summarize([result])
    assert report["usage"] == {"input_tokens": 8, "output_tokens": 3}
    assert report["inference_attempts_with_unknown_usage"] == 0


@pytest.mark.parametrize("usage", [None, [], "private"])
def test_invalid_usage_containers_fail_as_validated_input_errors(usage):
    result = sample_result().model_dump()
    result["attempts"][1]["usage"] = usage
    with pytest.raises(ValueError, match="usage"):
        summarize([result])
