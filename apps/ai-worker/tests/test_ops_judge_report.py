from copy import deepcopy
import hashlib
import json

import pytest

from hazard_ops.evaluation import REVIEW_DIMENSIONS, fingerprint, prepare_reviews
from hazard_ops.judge_runner import prepare_local_tasks
from hazard_worker.contracts import make_input
from scripts.report_judge_results import report
from test_ops_evaluation import completed_result


def write(path, content):
    path.write_text(json.dumps(content), encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def judge_package(tmp_path):
    package, judge = tmp_path / "review-package", tmp_path / "judge-local-v1"
    package.mkdir()
    judge.mkdir()
    requests = [make_input(f"case-{index}", f"group-{index}", "v1", "Panel was loose.") for index in range(54)]
    forms = prepare_reviews(requests, [completed_result(request) for request in requests])
    partitions = {"adjustment": forms[:18], "confirmation": forms[18:]}
    tasks = {}
    for partition, entries in partitions.items():
        write(package / f"{partition}-forms-private.json", entries)
        tasks[partition] = prepare_local_tasks(entries, {})
        write(judge / f"{partition}-tasks.json", tasks[partition])
    write(package / "neighbors-private.json", {})
    manifest = {"counts": {partition: len(entries) for partition, entries in partitions.items()},
                "files": {path.name: digest(path) for path in package.iterdir()},
                "analysis_bindings": {form["review_id"]: fingerprint(form["analysis"]) for form in forms}}
    write(package / "manifest.json", manifest)
    write(judge / "protocol.json", {"schema_version": "phase3-judge-local.v1", "max_calls": 54,
          "rater_version": "judge-fixture.v1", "review_manifest_sha256": digest(package / "manifest.json"),
          "sources": {}})
    return tmp_path, tasks


def response(partition, task):
    return {"partition": partition, "review_id": task["review_id"], "task_sha256": task["task_sha256"],
            "usage": {"prompt_eval_count": 10, "eval_count": 5},
            "ratings": [{"review_id": task["review_id"], "dimension": dimension,
                         "rating": "not_assessable" if dimension in task["required_not_assessable"] else 2,
                         "rater_version": "judge-fixture.v1"} for dimension in REVIEW_DIMENSIONS]}


def write_responses(directory, rows):
    (directory / "judge-local-v1/responses.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_judge_report_refuses_unknown_partition_before_counting(judge_package):
    directory, tasks = judge_package
    row = response("unexpected", tasks["adjustment"][0])
    write_responses(directory, [row])
    with pytest.raises(ValueError, match="identity|partition"):
        report(directory, directory / "output.json")
    assert not (directory / "output.json").exists()


def test_judge_report_recreates_tasks_from_frozen_package_before_trusting_matching_hashes(judge_package):
    directory, tasks = judge_package
    changed = deepcopy(tasks["adjustment"])
    changed[0]["data"]["narrative"] = "Changed report not in the frozen package."
    changed[0]["task_sha256"] = fingerprint({key: value for key, value in changed[0].items() if key != "task_sha256"})
    write(directory / "judge-local-v1/adjustment-tasks.json", changed)
    write_responses(directory, [response("adjustment", changed[0])])
    with pytest.raises(ValueError, match="task|package"):
        report(directory, directory / "output.json")


def test_judge_report_refuses_ratings_attached_to_another_known_review(judge_package):
    directory, tasks = judge_package
    row = response("adjustment", tasks["adjustment"][0])
    for rating in row["ratings"]:
        rating["review_id"] = tasks["adjustment"][1]["review_id"]
    write_responses(directory, [row])
    with pytest.raises(ValueError, match="rating|identity"):
        report(directory, directory / "output.json")


def test_judge_report_verifies_sources_registered_before_model_calls(judge_package):
    directory, tasks = judge_package
    path = directory / "judge-local-v1/protocol.json"
    protocol = json.loads(path.read_text(encoding="utf-8"))
    protocol["sources"] = {"apps/ai-worker/hazard_ops/judge_runner.py": "0" * 64}
    write(path, protocol)
    write_responses(directory, [response("adjustment", tasks["adjustment"][0])])
    with pytest.raises(ValueError, match="source"):
        report(directory, directory / "output.json")


@pytest.mark.parametrize("mutation", ["unknown_review", "wrong_partition", "duplicate", "task_hash",
                                     "missing_dimension", "duplicate_dimension", "empty_success",
                                     "mixed_version", "invalid_rating", "required_not_assessable",
                                     "failure_with_ratings"])
def test_judge_report_rejects_unbound_or_incomplete_success_records(judge_package, mutation):
    directory, tasks = judge_package
    row = response("adjustment", tasks["adjustment"][0])
    rows = [row]
    if mutation == "unknown_review":
        row["review_id"] = "unknown-review"
    elif mutation == "wrong_partition":
        row["partition"] = "confirmation"
    elif mutation == "duplicate":
        rows.append(deepcopy(row))
    elif mutation == "task_hash":
        row["task_sha256"] = "0" * 64
    elif mutation == "missing_dimension":
        row["ratings"].pop()
    elif mutation == "duplicate_dimension":
        row["ratings"][0] = deepcopy(row["ratings"][1])
    elif mutation == "empty_success":
        row["ratings"] = []
    elif mutation == "mixed_version":
        row["ratings"][0]["rater_version"] = "other-model.v1"
    elif mutation == "invalid_rating":
        row["ratings"][0]["rating"] = True
    elif mutation == "required_not_assessable":
        row["ratings"][2]["rating"] = 2
    else:
        row["error"] = "output_limit"
    write_responses(directory, rows)
    with pytest.raises(ValueError):
        report(directory, directory / "output.json")


@pytest.mark.parametrize("records", [0, 1, 53, 54])
def test_judge_report_is_complete_only_for_exact_registered_attempt_set(judge_package, records):
    directory, tasks = judge_package
    rows = [response(partition, task) for partition, entries in tasks.items() for task in entries][:records]
    if rows:
        rows[-1].update(error="output_limit", ratings=[])
    write_responses(directory, rows)
    output = directory / "output.json"
    report(directory, output)
    result = json.loads(output.read_text(encoding="utf-8"))
    assert result["status"] == ("complete" if records == 54 else "partial")
    assert result["submitted_attempts"] == records
    assert result["successful_attempts"] == max(records - 1, 0)
    assert result["human_judgments_observed"] == 0
    assert result["calibration_status"] == "not_established"
    assert result["cost_per_accepted"] is None
    assert result["known_api_subtotal_usd"] == "0"
    assert result["task_files_sha256"] == {
        f"{partition}-tasks.json": digest(directory / "judge-local-v1" / f"{partition}-tasks.json")
        for partition in tasks}
