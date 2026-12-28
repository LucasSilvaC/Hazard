import hashlib

import pytest

from hazard_ops.evaluation import evaluate
from hazard_ops.telemetry import summarize
from hazard_worker.batch import run_batch
from hazard_worker.contracts import make_input
from hazard_worker.inference import InferenceReply
from hazard_worker.provider import ProviderError

from hazard_ops.single_call import SingleCallEngine


class Client:
    metadata = {"provider": "synthetic_test_double", "model": "fixture"}

    def __init__(self, response):
        self.response = response
        self.calls = 0

    def generate(self, request, similar_cases, feedback=None):
        self.calls += 1
        assert similar_cases == []
        assert feedback is None
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def test_single_call_publishes_valid_evidence_without_retrieval_or_correction():
    request = make_input("case-1", "group-1", "v1", "Panel was loose.")
    content = {"report_id": request.report_id, "narrative_version": request.narrative_version,
               "narrative_sha256": request.narrative_sha256, "disposition": "determined",
               "classification": {"label": "Aircraft", "evidence": [{"quote": "Panel was loose."}]},
               "factors": [], "uncertainty_reasons": []}
    client = Client(InferenceReply(content, {"input_tokens": 50, "output_tokens": 20}))
    engine = SingleCallEngine(client)
    result = engine.run(request)
    assert result.status == "completed"
    assert result.published.classification.label == "Aircraft"
    assert result.graph_version == "hazard-single-call.v1"
    assert result.retrieval == {"index": {"kind": "none", "version": "single-call.v1"}, "cases": []}
    assert result.graph_config == {"max_corrections": 0, "provider_retries": 0, "retrieval_k": 0}
    assert client.calls == 1
    assert [event["node"] for event in result.attempts] == ["infer", "validate", "finalize"]
    assert result.attempts[0]["usage"] == {"input_tokens": 50, "output_tokens": 20}
    assert result.evidence_semantics == "not_assessed"
    assert engine.provenance["graph_version"] == result.graph_version


def test_failed_single_call_preserves_known_usage_without_raw_text_and_never_retries():
    request = make_input("case-1", "group-1", "v1", "Panel was loose.")
    client = Client(ProviderError("timeout", retryable=True,
                                  usage={"input_tokens": 12, "output_tokens": 0}))
    result = SingleCallEngine(client).run(request)
    assert result.status == "technical_failure"
    assert client.calls == 1
    assert result.published is None
    assert result.errors[0]["code"] == "timeout"
    assert result.attempts[0]["usage"] == {"input_tokens": 12, "output_tokens": 0}
    assert "response" not in result.attempts[0]


@pytest.mark.parametrize("disposition,quote,reason", [
    ("determined", "Invented fault", "quote_not_found"),
    ("ambiguous", "Panel was loose.", "ambiguous"),
])
def test_single_call_keeps_invalid_or_ambiguous_output_in_review(disposition, quote, reason):
    request = make_input("case-1", "group-1", "v1", "Panel was loose.")
    content = {"report_id": request.report_id, "narrative_version": request.narrative_version,
               "narrative_sha256": request.narrative_sha256, "disposition": disposition,
               "classification": {"label": "Aircraft", "evidence": [{"quote": quote}]},
               "factors": [], "uncertainty_reasons": []}
    client = Client(InferenceReply(content, {}))
    result = SingleCallEngine(client).run(request)
    assert result.status == "review_required"
    assert result.published is None
    assert reason in result.review_reasons
    assert client.calls == 1
    assert not any(event["node"] in {"correct", "retrieve"} for event in result.attempts)


def test_single_call_preserves_failed_raw_response_hash_usage_and_telemetry():
    request = make_input("case-1", "group-1", "v1", "Panel was loose.")
    raw = '{"partial":'
    client = Client(ProviderError("output_limit", raw_content=raw,
                                  usage={"input_tokens": 20, "output_tokens": 9}))
    result = SingleCallEngine(client).run(request)
    assert result.status == "technical_failure"
    assert result.attempts[0]["response"] == raw
    assert result.attempts[0]["output_sha256"] == hashlib.sha256(raw.encode("utf-8")).hexdigest()
    telemetry = summarize([result])
    assert telemetry["usage"] == {"input_tokens": 20, "output_tokens": 9}
    assert telemetry["inference_attempts_with_unknown_usage"] == 0
    assert "retrieve" not in telemetry["calls"]
    assert raw not in str(telemetry)


def test_single_call_rejects_changed_input_before_contacting_provider():
    request = make_input("case-1", "group-1", "v1", "Panel was loose.").model_dump()
    request["narrative"] = "Changed."
    client = Client(None)
    with pytest.raises(ValueError):
        SingleCallEngine(client).run(request)
    assert client.calls == 0


def test_single_call_sanitizes_unexpected_boundary_error_and_keeps_usage_unknown():
    request = make_input("case-1", "group-1", "v1", "Panel was loose.")
    client = Client(RuntimeError("sensitive-provider-detail"))
    result = SingleCallEngine(client).run(request)
    assert result.status == "technical_failure"
    assert result.errors[0]["code"] == "infer_boundary_error"
    assert "sensitive-provider-detail" not in result.model_dump_json()
    assert summarize([result])["inference_attempts_with_unknown_usage"] == 1


def test_single_call_batch_resumes_without_repeating_failed_cases_and_can_be_evaluated(tmp_path):
    request = make_input("case-1", "group-1", "v1", "Panel was loose.")
    client = Client(ProviderError("timeout", retryable=True))
    engine = SingleCallEngine(client)
    output = tmp_path / "results.jsonl"
    results = run_batch(engine, [request], output)
    resumed = run_batch(engine, [request], output, resume=True)
    assert resumed == results
    assert client.calls == 1
    report = evaluate([request], results, {"case-1": "Aircraft"})
    assert report["status_counts"]["technical_failure"] == 1
    assert report["metrics"]["macro_f1"] == 0
    assert report["coverage"] == 0
