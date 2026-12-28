import json

import pytest

from hazard_worker.contracts import AnalysisResult
from hazard_worker.corpus import BenchmarkCorpus, NarrativeDocument, narrative_digest


CLASSES = ["Human Factors", "Aircraft", "Procedure", "Company Policy", "Documentation", "Parts and Tools", "Other Operations"]


def synthetic_fixture(tmp_path):
    calibration = [NarrativeDocument("synthetic-A", "group-A", "v1", narrative_digest("Panel loose."), "Panel loose."),
        NarrativeDocument("synthetic-P", "group-P", "v1", narrative_digest("Procedure incomplete."), "Procedure incomplete.")]
    references = {"synthetic-A": {"target": "Aircraft", "group_id": "group-A"},
        "synthetic-P": {"target": "Procedure", "group_id": "group-P"}}
    metadata = {"scope": "synthetic", "manifest_sha256": "a" * 64, "counts": {"development": 1, "calibration": 2, "test": 1}}
    corpus = BenchmarkCorpus([], calibration, references, metadata, CLASSES)
    baseline = {"classes": CLASSES, "test_evaluated": False,
        "reproducibility": {"manifest_sha256": "a" * 64},
        "predictions": [{"accession_number": report.report_id, "group_id": report.group_id,
            "target": references[report.report_id]["target"], "predicted": "Aircraft", "majority": "Aircraft"} for report in calibration]}
    path = tmp_path / "synthetic-baseline.json"
    path.write_text(json.dumps(baseline), encoding="utf-8")
    return corpus, path


def synthetic_result(document, status="completed", label="Aircraft"):
    proposal = {"schema_version": "analysis-proposal.v1", "report_id": document.report_id,
        "narrative_version": document.narrative_version, "narrative_sha256": document.narrative_sha256,
        "disposition": "determined", "classification": {"label": label, "evidence": [{"quote": document.narrative}]},
        "factors": [], "uncertainty_reasons": []}
    return AnalysisResult(execution_id=f"synthetic-{document.report_id}",
        input={"report_id": document.report_id, "group_id": document.group_id,
            "narrative_version": document.narrative_version, "narrative_sha256": document.narrative_sha256},
        graph_version="synthetic-graph.v1", graph_config={"max_corrections": 1},
        prompt_version="synthetic-prompt.v1", prompt_sha256="b" * 64,
        inference_config={"provider": "synthetic_test_double"},
        retrieval={"index": {"id": "synthetic-index"}, "cases": []},
        status=status, published=proposal if status == "completed" else None,
        review_reasons=["ambiguous"] if status == "review_required" else [],
        errors=[{"code": "timeout", "node": "infer"}] if status == "technical_failure" else [],
        attempts=[{"node": "infer", "outcome": "provider_error" if status == "technical_failure" else "success",
            "usage": {"prompt_eval_count": 10, "eval_count": 5}}])


def test_failed_cases_stay_in_the_primary_accuracy_denominator(tmp_path):
    from hazard_worker.benchmark import evaluate_results

    corpus, baseline_path = synthetic_fixture(tmp_path)
    results = [synthetic_result(corpus.calibration[0]), synthetic_result(corpus.calibration[1], "technical_failure")]
    report = evaluate_results(corpus, results, baseline_path)
    assert report["engine"]["metrics"]["accuracy"] == 0.5


def test_complete_batch_with_zero_published_coverage_keeps_phase_open(tmp_path):
    from hazard_worker.benchmark import evaluate_results, render_report

    corpus, baseline_path = synthetic_fixture(tmp_path)
    results = [synthetic_result(document, "review_required") for document in corpus.calibration]
    report = evaluate_results(corpus, results, baseline_path)
    assert report["status"] == "complete"
    assert "fase 2 permanece aberta" in render_report(report)


def test_fixed_taxonomy_metrics_include_missing_cases_as_abstentions(tmp_path):
    from hazard_worker.benchmark import evaluate_results

    corpus, baseline_path = synthetic_fixture(tmp_path)
    report = evaluate_results(corpus, [synthetic_result(corpus.calibration[0])], baseline_path)
    metrics = report["engine"]["metrics"]
    assert metrics["macro_f1"] == 1 / 7
    assert metrics["per_class"]["Procedure"] == {"precision": 0, "recall": 0, "f1": 0, "support": 1}
    assert metrics["confusion_matrix"][2] == [0, 0, 0, 0, 0, 0, 0, 1]
    assert metrics["confusion_columns"] == CLASSES + ["__abstain__"]
    assert report["engine"]["coverage"] == {"completed": 1, "total": 2, "rate": 0.5}
    assert report["engine"]["status_counts"]["missing"] == 1


@pytest.mark.parametrize("mutation", ["duplicate", "reserved", "wrong_group", "wrong_version", "wrong_hash"])
def test_results_must_match_unique_calibration_narratives(tmp_path, mutation):
    from hazard_worker.benchmark import evaluate_results

    corpus, baseline_path = synthetic_fixture(tmp_path)
    raw = synthetic_result(corpus.calibration[0]).model_dump()
    if mutation == "duplicate":
        results = [AnalysisResult.model_validate(raw), AnalysisResult.model_validate(raw)]
    else:
        field = {"reserved": "report_id", "wrong_group": "group_id", "wrong_version": "narrative_version", "wrong_hash": "narrative_sha256"}[mutation]
        replacement = "0" * 64 if mutation == "wrong_hash" else "synthetic-reserved"
        raw["input"][field] = replacement
        if field != "group_id":
            raw["published"][field] = replacement
        results = [AnalysisResult.model_validate(raw)]
    with pytest.raises(ValueError, match="calibration|duplicate|identity"):
        evaluate_results(corpus, results, baseline_path)


def test_completed_artifacts_are_revalidated_against_the_original_narrative(tmp_path):
    from hazard_worker.benchmark import evaluate_results

    corpus, baseline_path = synthetic_fixture(tmp_path)
    raw = synthetic_result(corpus.calibration[0]).model_dump()
    raw["published"]["classification"]["evidence"] = [{"quote": "Fabricated fire"}]
    with pytest.raises(ValueError, match="evidence"):
        evaluate_results(corpus, [AnalysisResult.model_validate(raw)], baseline_path)


@pytest.mark.parametrize("mutation", ["classes", "test_used", "manifest", "missing", "duplicate", "group", "target", "prediction"])
def test_baseline_must_refer_to_the_same_calibration_protocol(tmp_path, mutation):
    from hazard_worker.benchmark import evaluate_results

    corpus, baseline_path = synthetic_fixture(tmp_path)
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    if mutation == "classes":
        baseline["classes"] = list(reversed(CLASSES))
    elif mutation == "test_used":
        baseline["test_evaluated"] = True
    elif mutation == "manifest":
        baseline["reproducibility"]["manifest_sha256"] = "0" * 64
    elif mutation == "missing":
        baseline["predictions"].pop()
    elif mutation == "duplicate":
        baseline["predictions"].append(baseline["predictions"][0])
    else:
        field = {"group": "group_id", "target": "target", "prediction": "predicted"}[mutation]
        baseline["predictions"][0][field] = "Wrong reference"
    baseline_path.write_text(json.dumps(baseline), encoding="utf-8")
    with pytest.raises(ValueError, match="baseline"):
        evaluate_results(corpus, [synthetic_result(corpus.calibration[0])], baseline_path)


@pytest.mark.parametrize("field", ["graph_version", "graph_config", "prompt_version", "prompt_sha256", "inference_config", "index"])
def test_different_execution_configurations_cannot_be_pooled(tmp_path, field):
    from hazard_worker.benchmark import evaluate_results

    corpus, baseline_path = synthetic_fixture(tmp_path)
    first = synthetic_result(corpus.calibration[0])
    second = synthetic_result(corpus.calibration[1], label="Procedure").model_dump()
    if field == "index":
        second["retrieval"]["index"] = {"id": "another-synthetic-index"}
    elif field == "prompt_sha256":
        second[field] = "0" * 64
    elif field in ("graph_config", "inference_config"):
        second[field]["changed"] = True
    else:
        second[field] = "another-version"
    with pytest.raises(ValueError, match="configuration"):
        evaluate_results(corpus, [first, AnalysisResult.model_validate(second)], baseline_path)


def test_no_engine_results_are_reported_as_blocked_without_an_engine_score(tmp_path):
    from hazard_worker.benchmark import evaluate_results

    corpus, baseline_path = synthetic_fixture(tmp_path)
    report = evaluate_results(corpus, [], baseline_path)
    assert report["status"] == "blocked"
    assert report["engine"]["metrics"] is None
    assert report["comparison"] is None
    assert report["engine"]["status_counts"]["missing"] == 2
    assert report["test_evaluated"] is False


def test_review_reasons_provider_failures_and_usage_remain_visible(tmp_path):
    from hazard_worker.benchmark import evaluate_results

    corpus, baseline_path = synthetic_fixture(tmp_path)
    completed = synthetic_result(corpus.calibration[0]).model_dump()
    completed["errors"] = [{"code": "timeout", "node": "infer"}]
    completed["attempts"].insert(0, {"node": "infer", "outcome": "provider_error"})
    review = synthetic_result(corpus.calibration[1], "review_required")
    report = evaluate_results(corpus, [AnalysisResult.model_validate(completed), review], baseline_path)
    assert report["status"] == "complete"
    assert report["execution_kind"] == "synthetic"
    assert report["engine"]["review_reasons"] == {"ambiguous": 1}
    assert report["engine"]["error_counts"] == {"timeout": 1}
    assert report["engine"]["calls"]["inference_attempts"] == 3
    assert report["engine"]["usage"]["prompt_eval_count"] == 20
    assert report["engine"]["usage"]["eval_count"] == 10
    assert len(report["predictions"]) == 2
    assert report["predictions"][1]["predicted"] == "__abstain__"
    assert "Panel loose." not in json.dumps(report)
    assert "Procedure incomplete." not in json.dumps(report)


def test_report_labels_synthetic_and_partial_evidence_without_hiding_abstentions(tmp_path):
    from hazard_worker.benchmark import evaluate_results, render_report

    corpus, baseline_path = synthetic_fixture(tmp_path)
    report = evaluate_results(corpus, [synthetic_result(corpus.calibration[0])], baseline_path)
    rendered = render_report(report)
    assert "sintética" in rendered
    assert "parcial" in rendered
    assert "absten" in rendered
    assert "Procedure" in rendered
    assert "teste final" in rendered
    assert "not_assessed" in rendered
    assert "Panel loose." not in rendered


@pytest.mark.parametrize("raw", [[], {"predictions": {}}, {"predictions": ["not-a-prediction"]}])
def test_malformed_baseline_is_rejected_as_an_artifact_error(tmp_path, raw):
    from hazard_worker.benchmark import evaluate_results

    corpus, baseline_path = synthetic_fixture(tmp_path)
    if isinstance(raw, dict) and isinstance(raw.get("predictions"), list):
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        baseline["predictions"] = raw["predictions"]
        raw = baseline
    baseline_path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="baseline"):
        evaluate_results(corpus, [], baseline_path)


def test_all_failures_produce_zero_scores_in_a_completed_batch(tmp_path):
    from hazard_worker.benchmark import evaluate_results

    corpus, baseline_path = synthetic_fixture(tmp_path)
    report = evaluate_results(corpus, [synthetic_result(document, "technical_failure") for document in corpus.calibration], baseline_path)
    assert report["status"] == "complete"
    assert report["engine"]["metrics"]["macro_f1"] == 0
    assert report["engine"]["metrics"]["accuracy"] == 0
    assert report["engine"]["coverage"]["rate"] == 0
    assert report["engine"]["status_counts"]["technical_failure"] == 2
    assert report["engine"]["error_counts"] == {"timeout": 2}
