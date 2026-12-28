import pytest

from hazard_eval.asrs import DatasetError
from hazard_eval.baseline import evaluate_partitions, train_model


def test_training_uses_only_development_narratives():
    reports = [
        {"narrative": "engine broken engine leak", "target": "Aircraft", "synopsis": "forbiddenmetadata"},
        {"narrative": "engine leak broken engine", "target": "Aircraft", "synopsis": "forbiddenmetadata"},
        {"narrative": "procedure missed checklist procedure", "target": "Procedure", "synopsis": "forbiddenmetadata"},
        {"narrative": "procedure checklist missed procedure", "target": "Procedure", "synopsis": "forbiddenmetadata"},
    ]
    model = train_model(reports)
    assert model.predict(["engine leak"])[0] == "Aircraft"
    assert "forbiddenmetadata" not in model["tfidf"].vocabulary_
    model.predict(["heldoutunique engine"])
    assert "heldoutunique" not in model["tfidf"].vocabulary_


def partition_fixture():
    partitions = {"development": [], "calibration": [], "test": []}
    for target, text in [("Aircraft", "engine leak broken engine"), ("Procedure", "procedure missed checklist procedure")]:
        for split, count in [("development", 6), ("calibration", 2), ("test", 1)]:
            for index in range(count):
                acn = f"{target}-{split}-{index}"
                partitions[split].append({"accession_number": acn, "group_id": acn, "narrative": text, "target": target, "event_month": "2020-01"})
    return partitions


def test_benchmark_scores_calibration_and_keeps_test_reserved():
    partitions = partition_fixture()
    partitions["test"][0].pop("narrative")
    report = evaluate_partitions(partitions, ["Aircraft", "Procedure"], bootstrap_repetitions=20)
    assert report["test_evaluated"] is False
    assert report["calibration"]["logistic_regression"]["macro_f1"] == 1.0
    assert report["calibration"]["majority"]["macro_f1"] == 1 / 3
    assert report["calibration"]["logistic_regression"]["confusion_matrix"] == [[2, 0], [0, 2]]
    assert len(report["predictions"]) == 4
    assert len(report["cross_validation"]["folds"]) == 3
    assert all(row["accession_number"] in {row["accession_number"] for row in partitions["calibration"]} for row in report["predictions"])


def test_benchmark_rejects_related_reports_across_splits_before_training():
    partitions = partition_fixture()
    partitions["calibration"][0]["group_id"] = partitions["development"][0]["group_id"]
    with pytest.raises(DatasetError, match="grupo"):
        evaluate_partitions(partitions, ["Aircraft", "Procedure"], bootstrap_repetitions=20)


def test_benchmark_rejects_unknown_targets_instead_of_omitting_them_from_macro_f1():
    partitions = partition_fixture()
    partitions["calibration"][0]["target"] = "Unmapped"
    with pytest.raises(DatasetError, match="taxonomia"):
        evaluate_partitions(partitions, ["Aircraft", "Procedure"], bootstrap_repetitions=20)
