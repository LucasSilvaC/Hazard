import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys

from hazard_ops.costing import estimate_cost
from hazard_ops.evaluation import evaluate, fingerprint, reference
from hazard_ops.finops import RateCard
from hazard_ops.telemetry import summarize
from hazard_worker.benchmark import score_predictions
from hazard_worker.validation import validate_input


ARMS = {"fixed_v3": "preserved-v3.jsonl", "single_call": "single.jsonl", "budget_local": "budget.jsonl"}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def verify_groups(requests, manifest):
    groups = {name: set() for name in ("development", "calibration", "test")}
    calibration = {}
    for assignment in manifest["assignments"]:
        split = assignment["split"]
        groups[split].add(assignment["group_id"])
        if split == "calibration":
            identifier = assignment["accession_number"]
            if identifier in calibration:
                raise ValueError("Duplicate calibration assignment")
            calibration[identifier] = assignment["group_id"]
    if any(groups[left] & groups[right] for left, right in
           (("development", "calibration"), ("development", "test"), ("calibration", "test"))):
        raise ValueError("Partition groups overlap")
    if calibration != {r.report_id: r.group_id for r in requests}:
        raise ValueError("Requests must describe the entire calibration partition")
    return {"disjoint": True, "group_counts": {name: len(entries) for name, entries in groups.items()}}


def baseline_metrics(requests, labels, baseline, classes):
    indexed = {}
    for prediction in baseline["predictions"]:
        identifier = prediction["accession_number"]
        if identifier in indexed:
            raise ValueError("Duplicate baseline identity")
        indexed[identifier] = prediction
    if set(indexed) != {r.report_id for r in requests} or baseline["classes"] != classes:
        raise ValueError("Baseline cohort or taxonomy differs")
    for request in requests:
        prediction = indexed[request.report_id]
        if (prediction["group_id"] != request.group_id or prediction["target"] != labels[request.report_id]
                or prediction["predicted"] not in classes):
            raise ValueError("Baseline references or groups differ")
    return score_predictions([labels[r.report_id] for r in requests],
                             [indexed[r.report_id]["predicted"] for r in requests], classes)


def summarize_arm(requests, labels, results, prices):
    evaluation = evaluate(requests, results, labels)
    telemetry = summarize(results)
    cost = estimate_cost(telemetry, RateCard(**prices))
    completed = evaluation["status_counts"]["completed"]
    matrix = evaluation["metrics"]["confusion_matrix"]
    correct = sum(matrix[index][index] for index in range(len(matrix)))
    evaluation.pop("execution_ids")
    cost.pop("execution_ids")
    return {"evaluation": evaluation,
            "publication": {"completed": completed, "correct": correct,
                            "conditional_error": 1 - correct / completed if completed else None},
            "literal_evidence": {"status": "revalidated", "published_analyses": completed},
            "telemetry": {name: telemetry[name] for name in
                          ("calls", "usage", "inference_attempts_with_unknown_usage", "latency", "scope")},
            "cost": cost}


def verify_retrieval(results, manifest):
    development = {row["accession_number"]: row["group_id"] for row in manifest["assignments"]
                   if row["split"] == "development"}
    checked = 0
    for result in results:
        query = result["input"]
        seen = set()
        for case in result["retrieval"].get("cases", []):
            identifier = case["report_id"]
            if (identifier in seen or identifier not in development or development[identifier] != case["group_id"]
                    or identifier == query["report_id"] or case["group_id"] == query["group_id"]
                    or case["narrative_sha256"] == query["narrative_sha256"]):
                raise ValueError("Retrieval violates development-only or query/group/duplicate exclusions")
            seen.add(identifier)
            checked += 1
    return {"development_only": True, "query_group_and_duplicate_exclusions": True, "cases_checked": checked}


def audit_bundle(directory, manifest_path, baseline_path, repository_root=None):
    directory = Path(directory)
    repository_root = Path(repository_root) if repository_root else None
    protocol = read_json(directory / "protocol.json")
    if protocol["schema_version"] != "phase3-local.v1" or protocol["test_evaluated"] is not False:
        raise ValueError("Only the preserved calibration protocol is supported")
    for name, expected in protocol["inputs"].items():
        if Path(name).name != name or digest(directory / name) != expected:
            raise ValueError("Historical input hash differs")
    if digest(directory / "baseline.json") != digest(baseline_path):
        raise ValueError("Historical baseline differs from versioned baseline")
    inputs = {name: digest(directory / name) for name in
              ("protocol.json", "requests.json", "labels.json", "baseline.json", *ARMS.values())}
    requests = [validate_input(raw) for raw in read_json(directory / "requests.json")]
    if len({r.report_id for r in requests}) != len(requests) or not requests:
        raise ValueError("Calibration requests must be nonempty and unique")
    if [reference(r) for r in requests] != protocol["cohort"]:
        raise ValueError("Calibration identities differ from registered cohort")
    labels = read_json(directory / "labels.json")
    manifest = read_json(manifest_path)
    groups = verify_groups(requests, manifest)
    baseline = read_json(baseline_path)
    if baseline.get("test_evaluated") is not False or manifest["classes"] != protocol["classes"]:
        raise ValueError("Taxonomy or reserved-test status differs")
    protected = {}
    historical_sources = {}
    if repository_root is not None:
        for name, expected in protocol["protected"].items():
            normalized = name.replace("\\", "/")
            if normalized.startswith(("apps/ai-worker/hazard_worker/", "evaluation/hazard_eval/")):
                if digest(repository_root / normalized) != expected:
                    raise ValueError("Frozen evaluator or worker source differs")
                protected[normalized] = expected
        for name, expected in protocol.get("sources", {}).items():
            normalized = name.replace("\\", "/")
            path = repository_root / normalized
            if normalized == "apps/ai-worker/scripts/phase3_local.py" and not path.exists():
                path = repository_root / "docs/phase-3/local-experiment-source.v1.py.txt"
            if digest(path) != expected:
                raise ValueError("Historical generator source or archived copy differs")
            historical_sources[path.relative_to(repository_root).as_posix()] = expected
        manifest_name = "evaluation/datasets/asrs-maintenance-v1.json"
        expected = protocol["protected"].get(manifest_name.replace("/", "\\"),
                                              protocol["protected"].get(manifest_name))
        if expected is None or digest(manifest_path) != expected:
            raise ValueError("Partition manifest differs from historical protocol")
    metrics = baseline_metrics(requests, labels, baseline, protocol["classes"])
    arms = {"tfidf_logistic_regression": {"metrics": metrics, "coverage": 1.0,
            "submitted": len(requests), "coverage_semantics": "class_predictions_only",
            "evidence": "not_assessed", "latency": "not_assessed", "cost": "not_assessed"}}
    for name, filename in ARMS.items():
        results = [json.loads(line) for line in (directory / filename).read_text(encoding="utf-8").splitlines()]
        retrieval_checks = verify_retrieval(results, manifest)
        arms[name] = summarize_arm(requests, labels, results, protocol["prices"])
        arms[name]["retrieval_integrity"] = retrieval_checks
        arms[name]["macro_f1_delta_vs_baseline"] = arms[name]["evaluation"]["metrics"]["macro_f1"] - metrics["macro_f1"]
    if inputs != {name: digest(directory / name) for name in inputs}:
        raise ValueError("Historical inputs changed during reanalysis")
    return {"schema_version": "phase6-historical-audit.v1", "scope": "observed-historical-calibration-only",
            "test_evaluated": False, "operational_approval": False,
            "new_model_calls": 0, "new_training_runs": 0, "authorized_api_budget_usd": "0",
            "expected": len(requests), "classes": protocol["classes"],
            "cohort_sha256": fingerprint(protocol["cohort"]), "partition_groups": groups,
            "inputs_sha256": inputs, "partition_manifest_sha256": digest(manifest_path),
            "frozen_sources_sha256": protected, "arms": arms,
            "historical_generator_sources_sha256": historical_sources,
            "not_assessed": ["semantic_evidence", "factor_quality", "retrieval_relevance", "expert_acceptance",
                             "judge_calibration", "end_to_end_latency", "economic_cost", "cost_per_accepted"],
            "decision": "operational_selection_not_supported",
            "limitations": ["Previously observed calibration; not independent final evaluation",
                            "One historical execution/seed; no causal or superiority inference",
                            "Partial cost-controlled arm retains missing results in the denominator",
                            "Structural completion and literal evidence do not imply semantic quality"]}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--history", type=Path, required=True)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.output.exists():
            raise FileExistsError("Output already exists; preserve previous evidence")
        root = args.repository.resolve()
        report = audit_bundle(args.history, root / "evaluation/datasets/asrs-maintenance-v1.json",
                              root / "evaluation/experiments/asrs-maintenance-baseline-v1.json", root)
        report["analysis_protocol_sha256"] = digest(root / "docs/phase-6/benchmark-protocol.md")
        report["analysis_source_sha256"] = digest(Path(__file__))
        report["evaluation_sources_sha256"] = {name: digest(Path(__file__).parent / name) for name in
                                                ("evaluation.py", "telemetry.py", "costing.py", "finops.py")}
        report["reanalysis_environment"] = {"python": platform.python_version(), "platform": platform.platform()}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
