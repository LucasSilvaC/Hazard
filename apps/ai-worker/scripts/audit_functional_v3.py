import argparse
import hashlib
import json
import math
import os
from collections import Counter
from pathlib import Path

import numpy as np

from hazard_worker.corpus import document_reference, load_benchmark


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def audit_index(root, corpus):
    directory = root / "apps/ai-worker/.runtime/index-v1"
    descriptor = read_json(directory / "index.json")
    metadata = descriptor["metadata"]
    assert sha256(directory / "documents.json") == metadata["documents_sha256"]
    assert sha256(directory / "vectors.npy") == metadata["vectors_sha256"]
    canonical = json.dumps({key: value for key, value in metadata.items() if key != "index_sha256"},
                           ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert hashlib.sha256(canonical.encode("utf-8")).hexdigest() == metadata["index_sha256"]
    documents = read_json(directory / "documents.json")
    assert len(documents) == len(corpus.development) == 1254
    expected = {document.report_id: document_reference(document) for document in corpus.development}
    assert {document["report_id"] for document in documents} == set(expected)
    for document in documents:
        assert {key: document[key] for key in expected[document["report_id"]]} == expected[document["report_id"]]
        assert hashlib.sha256(document["narrative"].encode("utf-8")).hexdigest() == document["narrative_sha256"]
    vectors = np.load(directory / "vectors.npy", allow_pickle=False)
    assert vectors.shape == (1254, 384)
    assert np.isfinite(vectors).all()
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1, rtol=1e-12, atol=1e-12)
    assert metadata["index_sha256"] == "afd7ebe3a2eff6d0cfe8b5ecfd3e82a18839b7a063a8e7b837a3f81f2a59cce5"
    return {"index_sha256": metadata["index_sha256"], "shape": list(vectors.shape),
            "groups": len({document["group_id"] for document in documents}), "embedding_calls": 0}


def metrics(targets, predictions, labels):
    columns = [*labels, "__abstain__"]
    confusion = [[sum(target == actual and prediction == expected
                      for target, prediction in zip(targets, predictions, strict=True))
                  for expected in columns] for actual in labels]
    scores = {}
    for index, label in enumerate(labels):
        tp = confusion[index][index]
        support = sum(confusion[index])
        selected = sum(row[index] for row in confusion)
        scores[label] = {"precision": tp / selected if selected else 0,
                         "recall": tp / support if support else 0,
                         "f1": 2 * tp / (selected + support) if selected + support else 0,
                         "support": support}
    return {"macro_f1": sum(row["f1"] for row in scores.values()) / len(labels),
            "accuracy": sum(target == prediction for target, prediction in
                            zip(targets, predictions, strict=True)) / len(targets),
            "per_class": scores, "confusion_matrix": confusion,
            "confusion_columns": columns}


def assert_equal(actual, expected):
    if isinstance(expected, dict):
        assert set(actual) == set(expected), (set(actual), set(expected))
        for key in expected:
            assert_equal(actual[key], expected[key])
    elif isinstance(expected, list):
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected, strict=True):
            assert_equal(left, right)
    elif isinstance(expected, float):
        assert math.isclose(actual, expected, abs_tol=1e-12), (actual, expected)
    else:
        assert actual == expected, (actual, expected)


def audit_results(corpus, path, protocol=None):
    encoded = path.read_bytes()
    assert encoded.endswith(b"\n"), "Incomplete last JSONL line"
    rows = [json.loads(line) for line in encoded.decode("utf-8").splitlines() if line.strip()]
    documents = {document.report_id: document for document in [*corpus.development, *corpus.calibration]}
    development = {document.report_id: document for document in corpus.development}
    identifiers = [row["input"]["report_id"] for row in rows]
    assert len(identifiers) == len(set(identifiers))
    configurations = set()
    observations = Counter()
    usage = Counter()
    errors = Counter()
    reasons = Counter()
    for row in rows:
        report_id = row["input"]["report_id"]
        document = documents[report_id]
        assert row["input"] == document_reference(document)
        signature = {key: row[key] for key in ("graph_version", "graph_config", "prompt_version", "prompt_sha256", "inference_config")}
        signature["index"] = row["retrieval"]["index"]
        configurations.add(json.dumps(signature, sort_keys=True))
        if protocol:
            assert row["graph_version"] == protocol["graph_version"]
            assert row["prompt_version"] == protocol["prompt_version"]
            assert row["prompt_sha256"] == protocol["prompt_sha256"]
            assert row["graph_config"] == protocol["configuration"]["graph"]
            assert row["inference_config"]["generation"] == protocol["configuration"]["generation"]
            for key in ("model", "digest", "server_version"):
                assert row["inference_config"][key] == protocol["configuration"]["inference"][key]
            assert row["retrieval"]["index"]["index_sha256"] == protocol["index_sha256"]
        for neighbor in row["retrieval"]["cases"]:
            candidate = development[neighbor["report_id"]]
            for key, expected in document_reference(candidate).items():
                assert neighbor[key] == expected
            assert candidate.report_id != document.report_id
            assert candidate.group_id != document.group_id
            assert candidate.narrative_sha256 != document.narrative_sha256
            observations["neighbors_verified"] += 1
        for index, attempt in enumerate(row["attempts"], 1):
            assert attempt["sequence"] == index
            if "response" in attempt:
                response = attempt["response"]
                assert isinstance(response, str)
                assert hashlib.sha256(response.encode("utf-8")).hexdigest() == attempt["output_sha256"]
                observations["response_hashes_verified"] += 1
            if attempt["node"] == "infer":
                observations["inference_attempts"] += 1
                observations["successful_inference_responses"] += attempt.get("outcome") == "success"
                usage.update(attempt.get("usage", {}))
            if attempt["node"] == "correct":
                observations["correction_cycles"] += 1
        errors.update(error["code"] for error in row["errors"])
        reasons.update(set(row["review_reasons"]))
        if row["status"] != "completed":
            assert row["published"] is None
            continue
        proposal = row["published"]
        assert proposal["disposition"] == "determined"
        assert proposal["classification"] is not None
        assert not proposal["uncertainty_reasons"] and not row["review_reasons"]
        assert len(proposal["factors"]) <= 5
        for key in ("report_id", "narrative_sha256", "narrative_version"):
            assert proposal[key] == row["input"][key]
        for claim in [proposal["classification"], *proposal["factors"]]:
            assert claim["evidence"]
            for evidence in claim["evidence"]:
                quote = evidence["quote"]
                assert quote.strip() and quote in document.narrative
                start, end = evidence.get("start"), evidence.get("end")
                assert (start is None) == (end is None)
                if start is not None:
                    assert type(start) is int and type(end) is int
                    assert 0 <= start < end <= len(document.narrative)
                    assert document.narrative[start:end] == quote
                observations["evidence_spans_verified"] += 1
        for factor in proposal["factors"]:
            observations["published_factors"] += 1
            observations["extractive_statements"] += factor["statement"] in document.narrative
        observations["publications_with_factors"] += bool(proposal["factors"])
    assert len(configurations) == 1
    if protocol:
        assert identifiers == protocol["expected_calibration_ids"], "Full calibration in fixed order required"
    return rows, {"sha256": sha256(path), "rows": len(rows),
                  "states": dict(Counter(row["status"] for row in rows)),
                  "observations": dict(observations), "usage": dict(usage),
                  "error_counts": dict(errors), "review_reasons": dict(reasons)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--protocol", type=Path)
    parser.add_argument("--score", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    corpus = load_benchmark(root / "evaluation/datasets/asrs-maintenance-v1.json")
    baseline_path = root / "evaluation/experiments/asrs-maintenance-baseline-v1.json"
    baseline = read_json(baseline_path)
    preserved = read_json(Path(os.environ["TEMP"]) / "hazard-phase2-preserved.json")
    for entry in preserved:
        assert sha256(Path(entry["path"])) == entry["sha256"].lower()
    for name, expected in baseline["reproducibility"]["source_sha256"].items():
        assert sha256(root / name) == expected
    adrs = list((root / "docs/adr").glob("adr-*.md"))
    assert len(adrs) == 5
    assert all('status: "Proposed"' in path.read_text(encoding="utf-8") for path in adrs)
    for suffix, filename in (("identity-context-v1", "calibration-qwen06b.jsonl"),
                             ("narrative-only-v2", "calibration-narrative-only-v2.jsonl")):
        artifact = read_json(root / f"evaluation/experiments/asrs-maintenance-engine-{suffix}.json")
        assert sha256(root / "apps/ai-worker/.runtime" / filename) == artifact["results_sha256"]
    protocol = read_json(args.protocol) if args.protocol else None
    rows, report = audit_results(corpus, args.results, protocol)
    report["preservation"] = {"protected": len(preserved), "baseline_sources": len(baseline["reproducibility"]["source_sha256"]),
                              "proposed_adrs": len(adrs), "previous_complete_runs": 2}
    report["index"] = audit_index(root, corpus)
    if protocol:
        snapshot = root / "apps/ai-worker/.runtime/functional-v3-source"
        for name, expected in protocol["reproducibility"]["source_sha256"].items():
            assert sha256(snapshot / name) == expected
            if name.startswith("apps/ai-worker/hazard_worker/"):
                assert sha256(root / name) == expected
        assert sha256(baseline_path) == protocol["baseline_sha256"]
        report["frozen_sources_verified"] = len(protocol["reproducibility"]["source_sha256"])
    if args.score:
        score = read_json(args.score)
        indexed = {row["input"]["report_id"]: row for row in rows}
        base_index = {row["accession_number"]: row for row in baseline["predictions"]}
        targets = [corpus.references[document.report_id]["target"] for document in corpus.calibration]
        prediction_sets = {"engine": [], "logistic_regression": [], "majority": []}
        for document in corpus.calibration:
            row = indexed.get(document.report_id)
            prediction_sets["engine"].append(row["published"]["classification"]["label"] if row and row["status"] == "completed" else "__abstain__")
            reference = base_index[document.report_id]
            assert reference["target"] == corpus.references[document.report_id]["target"]
            assert reference["group_id"] == document.group_id
            prediction_sets["logistic_regression"].append(reference["predicted"])
            prediction_sets["majority"].append(reference["majority"])
        recomputed = {name: metrics(targets, predictions, corpus.classes) for name, predictions in prediction_sets.items()}
        assert_equal(recomputed["engine"], score["engine"]["metrics"])
        for name in ("logistic_regression", "majority"):
            assert_equal(recomputed[name], score["baseline"][name])
        assert score["results_sha256"] == report["sha256"]
        assert score["test_evaluated"] is False
        report["independent_metrics"] = recomputed
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({key: value for key, value in report.items() if key not in ("review_reasons", "independent_metrics")}, indent=2))


if __name__ == "__main__":
    main()
