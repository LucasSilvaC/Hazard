import copy

import pytest

from hazard_ops.evaluation import evaluate
from hazard_worker.contracts import make_input


def test_absent_results_count_as_abstentions_in_every_expected_case():
    requests = [make_input("a", "g-a", "v1", "Panel was loose."),
                make_input("b", "g-b", "v1", "Procedure incomplete.")]
    report = evaluate(requests, [], {"a": "Aircraft", "b": "Procedure"})
    assert report["expected"] == 2
    assert report["metrics"]["accuracy"] == 0
    assert report["metrics"]["macro_f1"] == 0
    assert report["status_counts"]["missing"] == 2
    assert report["factors"]["status"] == "not_assessed"
    assert report["retrieval"]["status"] == "not_assessed"


def completed_result(request):
    from hazard_worker.contracts import AnalysisResult

    return AnalysisResult(execution_id="execution-" + request.report_id,
        input={name: getattr(request, name) for name in ("report_id", "group_id", "narrative_version", "narrative_sha256")},
        graph_version="synthetic.v1", graph_config={}, prompt_version="synthetic.v1", prompt_sha256="a" * 64,
        inference_config={"provider": "synthetic"}, retrieval={"index": {"version": "synthetic.v1"}, "cases": []},
        status="completed", published={"schema_version": "analysis-proposal.v1", "report_id": request.report_id,
            "narrative_version": request.narrative_version, "narrative_sha256": request.narrative_sha256,
            "disposition": "determined", "classification": {"label": "Aircraft", "evidence": [{"quote": request.narrative}]},
            "factors": [], "uncertainty_reasons": []}, review_reasons=[], errors=[], attempts=[])


def test_partial_results_use_all_expected_cases_and_fixed_seven_classes():
    requests = [make_input("a", "g-a", "v1", "Panel was loose."),
                make_input("b", "g-b", "v1", "Procedure incomplete.")]
    report = evaluate(requests, [completed_result(requests[0])], {"a": "Aircraft", "b": "Procedure"})
    assert report["submitted"] == 1
    assert report["metrics"]["accuracy"] == 0.5
    assert report["metrics"]["macro_f1"] == 1 / 7
    assert report["coverage"] == 0.5
    assert report["status_counts"] == {"completed": 1, "review_required": 0, "technical_failure": 0, "missing": 1}
    assert len(report["cohort_sha256"]) == 64


def test_review_forms_bind_narrative_execution_and_configuration_without_gold_labels():
    from hazard_ops.evaluation import prepare_reviews

    request = make_input("a", "g-a", "v1", "Panel was loose.")
    forms = prepare_reviews([request], [completed_result(request)])
    assert len(forms) == 1
    form = forms[0]
    assert form["reference"]["narrative_sha256"] == request.narrative_sha256
    assert form["execution_id"] == "execution-a"
    assert form["rubric_version"] == "hazard-review.v1"
    assert len(form["configuration_sha256"]) == 64
    assert "target" not in form
    assert form["narrative"] == request.narrative
    assert set(form["dimensions"]) == {"fidelity", "support", "relevance", "uncertainty"}
    assert form["ratings"] == {dimension: None for dimension in form["dimensions"]}


def rating(form, dimension, score, version):
    return {"review_id": form["review_id"], "dimension": dimension, "rating": score, "rater_version": version}


def test_agreement_keeps_missing_ratings_visible_and_computes_kappa_per_dimension():
    from hazard_ops.evaluation import evaluate_agreement, prepare_reviews

    requests = [make_input(identifier, "g-" + identifier, "v1", "Panel was loose.") for identifier in ("a", "b", "c", "d")]
    forms = prepare_reviews(requests, [completed_result(request) for request in requests])
    human = [rating(form, "fidelity", score, "human-protocol.v1") for form, score in zip(forms, [0, 0, 2, 2], strict=True)]
    judge = [rating(form, "fidelity", score, "judge.v1") for form, score in zip(forms, [0, 2, 2, 2], strict=True)]
    report = evaluate_agreement(forms, human, judge)
    assert report["expected_ratings"] == 16
    assert report["numeric_pairs"] == 4
    assert report["paired_coverage"] == 0.25
    assert report["dimensions"]["fidelity"]["exact_agreement"] == 0.75
    assert report["dimensions"]["fidelity"]["cohen_kappa"] == 0.5
    assert report["dimensions"]["support"]["cohen_kappa"] is None
    assert report["missing_human"] == 12
    assert report["missing_judge"] == 12
    assert report["calibration_status"] == "not_established"


def test_factor_metrics_require_gold_and_keep_missing_predictions_in_recall():
    from hazard_ops.evaluation import score_factor_sets

    report = score_factor_sets({"a": ["f1", "extra"]}, {"a": ["f1"], "b": ["f2"]})
    assert report["precision"] == 0.5
    assert report["recall"] == 0.5
    assert report["f1"] == 0.5
    assert report["annotated_queries"] == 2
    assert report["missing_predictions"] == 1
    assert score_factor_sets({}, {})["status"] == "not_assessed"


def test_retrieval_requires_explicit_judgments_and_counts_missing_queries():
    from hazard_ops.evaluation import score_retrieval

    report = score_retrieval({"a": ["related-1", "unrelated"]}, {"a": ["related-1", "related-2"], "b": ["related-3"], "c": []}, 1)
    assert report["recall_at_k"] == 0.25
    assert report["micro_recall_at_k"] == 1 / 3
    assert report["annotated_queries"] == 3
    assert report["eligible_queries"] == 2
    assert report["queries_without_relevant"] == 1
    assert report["missing_rankings"] == 2
    assert score_retrieval({}, {}, 3)["status"] == "not_assessed"


@pytest.mark.parametrize("mutation", ["duplicate_request", "duplicate_result", "unknown_result", "wrong_group", "wrong_hash", "invented_evidence", "missing_label", "unknown_label", "mixed_configuration"])
def test_evaluation_refuses_mismatched_or_unverifiable_inputs(mutation):
    requests = [make_input("a", "g-a", "v1", "Panel was loose."), make_input("b", "g-b", "v1", "Procedure incomplete.")]
    results = [completed_result(request) for request in requests]
    labels = {"a": "Aircraft", "b": "Procedure"}
    if mutation == "duplicate_request":
        requests.append(requests[0])
    elif mutation == "duplicate_result":
        results.append(results[0])
    elif mutation == "unknown_result":
        results.append(completed_result(make_input("extra", "other", "v1", "Other narrative.")))
    elif mutation == "wrong_group":
        results[0].input.group_id = "different"
    elif mutation == "wrong_hash":
        results[0].input.narrative_sha256 = "c" * 64
        results[0].published.narrative_sha256 = "c" * 64
    elif mutation == "invented_evidence":
        results[0].published.classification.evidence[0].quote = "Invented detail."
    elif mutation == "missing_label":
        labels.pop("a")
    elif mutation == "unknown_label":
        labels["a"] = "Root Cause"
    elif mutation == "mixed_configuration":
        results[1].prompt_version = "other.v1"
    with pytest.raises(ValueError):
        evaluate(requests, results, labels)


def test_cohort_is_order_independent_and_binds_reference_labels_and_exact_narrative():
    requests = [make_input("a", "g-a", "v1", "Panel was loose."), make_input("b", "g-b", "v1", "Procedure incomplete.")]
    labels = {"a": "Aircraft", "b": "Procedure"}
    report = evaluate(requests, [], labels)
    reversed_report = evaluate(list(reversed(requests)), [], labels)
    changed_report = evaluate(requests, [], {"a": "Procedure", "b": "Procedure"})
    assert report["cohort_sha256"] == reversed_report["cohort_sha256"]
    assert report["cohort_sha256"] != changed_report["cohort_sha256"]
    assert report["configuration_sha256"] is None
    assert report["execution_ids"] == []


@pytest.mark.parametrize("status", ["review_required", "technical_failure"])
def test_review_and_failure_are_abstentions_and_keep_separate_statuses(status):
    request = make_input("a", "g-a", "v1", "Panel was loose.")
    raw = completed_result(request).model_dump()
    raw.update(status=status, published=None, review_reasons=["ambiguous"] if status == "review_required" else [],
               errors=[{"code": "timeout"}] if status == "technical_failure" else [])
    report = evaluate([request], [raw], {"a": "Aircraft"})
    assert report["metrics"]["accuracy"] == 0
    assert report["coverage"] == 0
    assert report["status_counts"][status] == 1
    assert report["status"] == "complete"
    assert report["execution_ids"] == ["execution-a"]


@pytest.mark.parametrize("mutation", ["duplicate_rating", "unknown_review", "unknown_dimension", "boolean_score", "float_score", "missing_version", "mixed_version", "altered_narrative", "altered_analysis", "duplicate_form"])
def test_agreement_refuses_unbound_ratings_and_altered_forms(mutation):
    from hazard_ops.evaluation import evaluate_agreement, prepare_reviews

    requests = [make_input("a", "g-a", "v1", "Panel was loose."), make_input("b", "g-b", "v1", "Panel was loose.")]
    forms = prepare_reviews(requests, [completed_result(request) for request in requests])
    human = [rating(form, "fidelity", 2, "human.v1") for form in forms]
    judge = [rating(form, "fidelity", 2, "judge.v1") for form in forms]
    if mutation == "duplicate_rating":
        human.append(copy.deepcopy(human[0]))
    elif mutation == "unknown_review":
        judge[0]["review_id"] = "unbound"
    elif mutation == "unknown_dimension":
        judge[0]["dimension"] = "made_up"
    elif mutation == "boolean_score":
        judge[0]["rating"] = True
    elif mutation == "float_score":
        judge[0]["rating"] = 1.0
    elif mutation == "missing_version":
        judge[0].pop("rater_version")
    elif mutation == "mixed_version":
        judge[0]["rater_version"] = "judge.v2"
    elif mutation == "altered_narrative":
        forms[0]["narrative"] = "Altered narrative."
    elif mutation == "altered_analysis":
        forms[0]["analysis"]["prompt_version"] = "changed.v1"
    elif mutation == "duplicate_form":
        forms.append(copy.deepcopy(forms[0]))
    with pytest.raises(ValueError):
        evaluate_agreement(forms, human, judge)


def test_agreement_constant_scores_have_undefined_kappa_and_not_assessable_is_explicit():
    from hazard_ops.evaluation import evaluate_agreement, prepare_reviews

    request = make_input("a", "g-a", "v1", "Panel was loose.")
    forms = prepare_reviews([request], [completed_result(request)])
    form = forms[0]
    human = [rating(form, "fidelity", 2, "human.v1"), rating(form, "relevance", "not_assessable", "human.v1")]
    judge = [rating(form, "fidelity", 2, "judge.v1"), rating(form, "relevance", 1, "judge.v1")]
    report = evaluate_agreement(forms, human, judge)
    assert report["dimensions"]["fidelity"]["exact_agreement"] == 1
    assert report["dimensions"]["fidelity"]["cohen_kappa"] is None
    assert report["numeric_pairs"] == 1
    assert report["not_assessable_pairs"] == 1
    assert report["paired_coverage"] == 0.25
    assert report["missing_human"] == 2


@pytest.mark.parametrize("predictions,references", [({"a": "factor"}, {"a": []}), ({"a": ["f", "f"]}, {"a": []}), ({"unknown": []}, {"a": []})])
def test_factor_metrics_reject_unannotated_or_invalid_factor_sets(predictions, references):
    from hazard_ops.evaluation import score_factor_sets

    with pytest.raises(ValueError):
        score_factor_sets(predictions, references)


def test_empty_factor_sets_report_undefined_ratios_without_inventing_semantic_quality():
    from hazard_ops.evaluation import score_factor_sets

    report = score_factor_sets({"a": []}, {"a": []})
    assert report["precision"] is None
    assert report["recall"] is None
    assert report["f1"] is None


@pytest.mark.parametrize("rankings,relevance,k,exclusions", [
    ({"a": ["a"]}, {"a": ["b"]}, 1, None),
    ({"a": ["duplicate"]}, {"a": ["b"]}, 1, {"a": ["duplicate"]}),
    ({"a": ["b", "b"]}, {"a": ["b"]}, 1, None),
    ({"a": ["b"]}, {"a": ["b"]}, True, None),
    ({"a": ["b"]}, {"a": ["b"]}, 0, None),
    ({"a": {"b"}}, {"a": ["b"]}, 1, None),
    ({"unannotated": []}, {"a": ["b"]}, 1, None),
])
def test_retrieval_metrics_refuse_excluded_duplicate_or_unannotated_queries(rankings, relevance, k, exclusions):
    from hazard_ops.evaluation import score_retrieval

    with pytest.raises(ValueError):
        score_retrieval(rankings, relevance, k, exclusions)
