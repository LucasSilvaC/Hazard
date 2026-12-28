import pytest

from hazard_worker.contracts import make_input
from hazard_worker.graph import AnalysisEngine, GraphConfig
from hazard_worker.inference import GenerationConfig, InferenceReply
from hazard_worker.provider import ProviderError


class SyntheticRetriever:
    metadata = {"kind": "synthetic_test_double"}

    def search(self, request, k=3):
        return []


class SyntheticInference:
    metadata = {"provider": "synthetic_test_double"}

    def __init__(self, responses):
        self.responses = iter(responses)

    def generate(self, request, similar_cases, feedback=None):
        response = next(self.responses)
        if isinstance(response, Exception):
            raise response
        return InferenceReply(response, {})


def proposal(request, disposition="determined"):
    return {"schema_version": "analysis-proposal.v1", "report_id": request.report_id,
            "narrative_version": request.narrative_version, "narrative_sha256": request.narrative_sha256,
            "disposition": disposition,
            "classification": {"label": "Aircraft", "evidence": [{"quote": "Panel was loose."}]},
            "factors": [], "uncertainty_reasons": [] if disposition == "determined" else ["unclear primary problem"]}


def test_ambiguous_analysis_is_routed_to_review_without_publishing_claims():
    request = make_input("synthetic-1", "g1", "v1", "Panel was loose.")
    result = AnalysisEngine(SyntheticInference([proposal(request, "ambiguous")]), SyntheticRetriever()).run(request)
    assert result.status == "review_required"
    assert "ambiguous" in result.review_reasons
    assert result.published is None
    assert result.evidence_semantics == "not_assessed"


def test_invalid_evidence_is_corrected_once_and_only_verified_proposal_is_published():
    request = make_input("synthetic-1", "g1", "v1", "Panel was loose.")
    invalid = proposal(request)
    invalid["classification"]["evidence"] = [{"quote": "Invented maintenance error"}]
    result = AnalysisEngine(SyntheticInference([invalid, proposal(request)]), SyntheticRetriever()).run(request)
    assert result.status == "completed"
    assert result.published.classification.evidence[0].quote == "Panel was loose."
    assert any(attempt["node"] == "correct" for attempt in result.attempts)
    assert any(issue["code"] == "quote_not_found" for attempt in result.attempts for issue in attempt.get("issues", []))


def test_exhausted_transient_provider_calls_terminate_as_technical_failure():
    request = make_input("synthetic-1", "g1", "v1", "Panel was loose.")
    client = SyntheticInference([ProviderError("timeout", True), ProviderError("timeout", True)])
    result = AnalysisEngine(client, SyntheticRetriever(), GraphConfig(provider_retries=1)).run(request)
    assert result.status == "technical_failure"
    assert result.published is None
    failures = [attempt for attempt in result.attempts if attempt["node"] == "infer" and attempt["outcome"] == "provider_error"]
    assert len(failures) == 2
    assert [attempt["technical_attempt"] for attempt in failures] == [1, 2]
    assert len(result.errors) == 2



@pytest.mark.parametrize("content,reason", [("{bad-json", "schema_invalid"), ({}, "schema_invalid")])
def test_structurally_invalid_output_exhausts_corrections_and_goes_to_review(content, reason):
    request = make_input("synthetic-1", "g1", "v1", "Panel was loose.")
    result = AnalysisEngine(SyntheticInference([content, content]), SyntheticRetriever()).run(request)
    assert result.status == "review_required"
    assert reason in result.review_reasons
    assert "corrections_exhausted" in result.review_reasons
    assert len([attempt for attempt in result.attempts if attempt["node"] == "infer"]) == 2


def test_nonretryable_provider_failure_does_not_consume_correction_budget():
    request = make_input("synthetic-1", "g1", "v1", "Panel was loose.")
    result = AnalysisEngine(SyntheticInference([ProviderError("http_401")]), SyntheticRetriever()).run(request)
    assert result.status == "technical_failure"
    assert len(result.errors) == 1
    assert not any(attempt["node"] == "correct" for attempt in result.attempts)


def test_transient_error_can_recover_and_remains_in_execution_history():
    request = make_input("synthetic-1", "g1", "v1", "Panel was loose.")
    result = AnalysisEngine(SyntheticInference([ProviderError("timeout", True), proposal(request)]), SyntheticRetriever()).run(request)
    assert result.status == "completed"
    assert result.errors[0]["code"] == "timeout"
    assert len([attempt for attempt in result.attempts if attempt["node"] == "infer"]) == 2


def test_insufficient_evidence_is_inconclusive_even_when_structure_is_valid():
    request = make_input("synthetic-1", "g1", "v1", "Panel was loose.")
    result = AnalysisEngine(SyntheticInference([proposal(request, "insufficient_evidence")]), SyntheticRetriever()).run(request)
    assert result.status == "review_required"
    assert "insufficient_evidence" in result.review_reasons


def test_bad_input_identity_is_rejected_before_execution():
    request = make_input("synthetic-1", "g1", "v1", "Panel was loose.").model_dump()
    request["narrative"] = "Changed narrative"
    with pytest.raises(ValueError, match="SHA|sha"):
        AnalysisEngine(SyntheticInference([]), SyntheticRetriever()).run(request)


@pytest.mark.parametrize("options", [{"provider_retries": 1.5}, {"max_corrections": True}, {"retrieval_k": 3.2}])
def test_graph_rejects_noninteger_limits_before_execution(options):
    with pytest.raises(ValueError, match="integer"):
        GraphConfig(**options)


@pytest.mark.parametrize("options", [{"seed": False}, {"num_ctx": 16384.5}, {"num_predict": True}])
def test_generation_rejects_noninteger_limits_before_execution(options):
    with pytest.raises(ValueError, match="integer"):
        GenerationConfig(**options)
