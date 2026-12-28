import json
from pathlib import Path
from typing import get_args

import jsonschema
import pytest

from hazard_worker.contracts import AnalysisProposal, AnalysisResult, PrimaryProblem, export_schemas, make_input
from hazard_worker.validation import validate_input, validate_proposal


def proposal_for(request, quote="Panel loose."):
    return {
        "schema_version": "analysis-proposal.v1",
        "report_id": request.report_id,
        "narrative_version": request.narrative_version,
        "narrative_sha256": request.narrative_sha256,
        "disposition": "determined",
        "classification": {"label": "Aircraft", "evidence": [{"quote": quote}]},
        "factors": [{"statement": "Loose panel reported", "evidence": [{"quote": quote}]}],
        "uncertainty_reasons": [],
    }


def test_rejects_fabricated_evidence_instead_of_publishing_factors():
    request = make_input("synthetic-1", "group-1", "v1", "Panel loose.")
    report = validate_proposal(request, proposal_for(request, "Engine on fire."))
    assert not report.valid
    assert {issue.code for issue in report.issues} == {"quote_not_found"}
    assert report.evidence_semantics == "not_assessed"


def test_revalidates_mutated_model_instances_instead_of_accepting_empty_evidence():
    request = make_input("synthetic-mutated", "group-1", "v1", "Panel loose.")
    proposal = AnalysisProposal.model_validate(proposal_for(request))
    proposal.classification.evidence[0].quote = ""
    report = validate_proposal(request, proposal)
    assert not report.valid
    assert any(issue.code == "schema_invalid" for issue in report.issues)


def test_offsets_use_unicode_code_points_and_reject_wrong_occurrences():
    request = make_input("synthetic-unicode", "group-1", "v1", "🔧 Painel solto.")
    proposal = proposal_for(request, "Painel")
    proposal["classification"]["evidence"] = [{"quote": "Painel", "start": 3, "end": 9}]
    report = validate_proposal(request, proposal)
    assert not report.valid
    assert [issue.code for issue in report.issues] == ["offset_mismatch"]
    proposal["classification"]["evidence"] = [{"quote": "Painel", "start": 2, "end": 8}]
    assert validate_proposal(request, proposal).valid


def test_input_hash_must_identify_the_exact_utf8_narrative():
    request = make_input("synthetic-hash", "group-1", "v1", "Ação\r\n")
    changed = request.model_dump()
    changed["narrative"] = "Ação\n"
    with pytest.raises(ValueError, match="narrative_sha256"):
        validate_input(changed)
    assert validate_input(request.model_dump()) == request


@pytest.mark.parametrize("field,replacement", [
    ("report_id", "another-report"),
    ("narrative_version", "v2"),
    ("narrative_sha256", "0" * 64),
])
def test_proposal_is_bound_to_the_input_identity(field, replacement):
    request = make_input("synthetic-version", "group-1", "v1", "Panel loose.")
    proposal = proposal_for(request)
    proposal[field] = replacement
    report = validate_proposal(request, proposal)
    assert not report.valid
    assert [issue.code for issue in report.issues] == ["narrative_identity_mismatch"]
    assert report.issues[0].path == field


@pytest.mark.parametrize("raw", [
    "this is not JSON", [], {"classification": {"label": "Cause root"}},
])
def test_malformed_proposals_produce_issues_instead_of_crashing(raw):
    request = make_input("synthetic-invalid", "group-1", "v1", "Panel loose.")
    report = validate_proposal(request, raw)
    assert report.proposal is None
    assert not report.valid
    assert {issue.code for issue in report.issues} == {"schema_invalid"}


@pytest.mark.parametrize("offset", [{"start": 0}, {"end": 12}])
def test_offsets_must_be_provided_as_a_pair(offset):
    request = make_input("synthetic-offset", "group-1", "v1", "Panel loose.")
    proposal = proposal_for(request)
    proposal["classification"]["evidence"] = [{"quote": "Panel loose.", **offset}]
    report = validate_proposal(request, proposal)
    assert not report.valid
    assert [issue.code for issue in report.issues] == ["offset_pair_required"]


def test_determined_proposal_requires_a_classification():
    request = make_input("synthetic-missing", "group-1", "v1", "Panel loose.")
    proposal = proposal_for(request)
    proposal["classification"] = None
    report = validate_proposal(request, proposal)
    assert not report.valid
    assert [issue.code for issue in report.issues] == ["classification_missing"]


def result_for(request, proposal):
    return {
        "execution_id": "synthetic-execution-1",
        "input": request.model_dump(exclude={"schema_version", "narrative"}),
        "graph_version": "graph.v1",
        "graph_config": {"max_corrections": 1},
        "prompt_version": "prompt.v1",
        "prompt_sha256": "1" * 64,
        "inference_config": {"model": "synthetic-model"},
        "retrieval": {"index_version": "synthetic-index"},
        "status": "completed",
        "published": proposal,
        "review_reasons": [],
        "errors": [],
        "attempts": [],
    }


def test_completed_result_cannot_publish_an_ambiguous_proposal():
    request = make_input("synthetic-publication", "group-1", "v1", "Panel loose.")
    proposal = proposal_for(request)
    proposal["disposition"] = "ambiguous"
    proposal["uncertainty_reasons"] = ["Insufficient context"]
    with pytest.raises(ValueError, match="determined"):
        AnalysisResult.model_validate(result_for(request, proposal))


@pytest.mark.parametrize("status", ["review_required", "technical_failure"])
def test_inconclusive_results_do_not_publish_validated_claims(status):
    request = make_input("synthetic-review", "group-1", "v1", "Panel loose.")
    result = result_for(request, proposal_for(request))
    result["status"] = status
    result["review_reasons"] = ["ambiguous"] if status == "review_required" else []
    result["errors"] = [{"code": "provider_unavailable"}] if status == "technical_failure" else []
    with pytest.raises(ValueError, match="publish"):
        AnalysisResult.model_validate(result)


@pytest.mark.parametrize("status,reason", [("review_required", "review reason"), ("technical_failure", "technical error")])
def test_inconclusive_results_explain_why_they_stopped(status, reason):
    request = make_input("synthetic-stop", "group-1", "v1", "Panel loose.")
    result = result_for(request, None)
    result["status"] = status
    with pytest.raises(ValueError, match=reason):
        AnalysisResult.model_validate(result)


def test_publication_cannot_attach_a_proposal_from_another_narrative():
    request = make_input("synthetic-result", "group-1", "v1", "Panel loose.")
    proposal = proposal_for(request)
    proposal["narrative_version"] = "v2"
    with pytest.raises(ValueError, match="identity"):
        AnalysisResult.model_validate(result_for(request, proposal))


def test_exported_versioned_schemas_validate_results_and_reject_unknown_classes(tmp_path):
    export_schemas(tmp_path)
    assert {path.name for path in tmp_path.iterdir()} == {
        "analysis-input.v1.json", "analysis-proposal.v1.json", "analysis-result.v1.json",
    }
    request = make_input("synthetic-schema", "group-1", "v1", "Panel loose.")
    proposal = proposal_for(request)
    proposal_schema = json.loads((tmp_path / "analysis-proposal.v1.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(proposal_schema)
    jsonschema.validate(proposal, proposal_schema)
    proposal["classification"]["label"] = "Root cause"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(proposal, proposal_schema)


def test_committed_schemas_match_the_executable_contracts(tmp_path):
    expected_directory = Path(__file__).resolve().parents[3] / "contracts" / "schemas"
    for generated in export_schemas(tmp_path):
        assert generated.read_bytes() == (expected_directory / generated.name).read_bytes()


def test_contract_uses_the_unchanged_phase_one_taxonomy():
    taxonomy_path = Path(__file__).resolve().parents[3] / "evaluation" / "datasets" / "taxonomy-v0.json"
    taxonomy = json.loads(taxonomy_path.read_text(encoding="utf-8"))
    assert list(get_args(PrimaryProblem)) == taxonomy["classes"]


@pytest.mark.parametrize("mutation", ["unknown_class", "factor_without_evidence", "empty_quote", "blank_quote", "negative_offset", "boolean_offset", "unknown_field", "wrong_schema"])
def test_schema_rejects_missing_evidence_or_noncanonical_fields(mutation):
    request = make_input("synthetic-required", "group-1", "v1", "Panel loose.")
    proposal = proposal_for(request)
    if mutation == "unknown_class":
        proposal["classification"]["label"] = "Maintenance"
    elif mutation == "factor_without_evidence":
        proposal["factors"][0]["evidence"] = []
    elif mutation in ("empty_quote", "blank_quote"):
        proposal["factors"][0]["evidence"][0]["quote"] = "" if mutation == "empty_quote" else "  "
    elif mutation in ("negative_offset", "boolean_offset"):
        proposal["factors"][0]["evidence"][0]["start"] = -1 if mutation == "negative_offset" else True
    elif mutation == "unknown_field":
        proposal["synopsis"] = "Reference material"
    else:
        proposal["schema_version"] = "analysis-proposal.v2"
    report = validate_proposal(request, proposal)
    assert not report.valid
    assert {issue.code for issue in report.issues} == {"schema_invalid"}


def test_literal_verification_does_not_claim_semantic_support():
    request = make_input("synthetic-semantic", "group-1", "v1", "Panel loose.")
    proposal = proposal_for(request)
    proposal["factors"][0]["statement"] = "The aircraft was destroyed by a volcanic eruption"
    report = validate_proposal(request, json.dumps(proposal))
    assert report.valid
    assert report.evidence_semantics == "not_assessed"


@pytest.mark.parametrize("offsets", [(0, 0), (0, 100), (5, 2)])
def test_offsets_must_stay_inside_the_exact_narrative(offsets):
    request = make_input("synthetic-limits", "group-1", "v1", "Panel loose.")
    proposal = proposal_for(request)
    proposal["factors"][0]["evidence"][0].update(start=offsets[0], end=offsets[1])
    report = validate_proposal(request, proposal)
    assert not report.valid
    assert {issue.code for issue in report.issues} == {"offset_mismatch"}
