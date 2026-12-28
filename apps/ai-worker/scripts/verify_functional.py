import argparse
import hashlib
import json
import os
from collections import Counter
from pathlib import Path

from hazard_worker.batch import read_results
from hazard_worker.benchmark import uniform_configuration
from hazard_worker.contracts import AnalysisInput
from hazard_worker.corpus import document_reference, load_benchmark
from hazard_worker.retrieval import LocalVectorIndex
from hazard_worker.validation import validate_proposal


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_preservation(root):
    preserved = json.loads((Path(os.environ["TEMP"]) / "hazard-phase2-preserved.json").read_text(encoding="utf-8-sig"))
    for entry in preserved:
        assert digest(entry["path"]) == entry["sha256"].lower(), entry["path"]
    baseline = json.loads((root / "evaluation/experiments/asrs-maintenance-baseline-v1.json").read_text(encoding="utf-8"))
    sources = baseline["reproducibility"]["source_sha256"]
    for name, expected in sources.items():
        assert digest(root / name) == expected, name
    previous = {}
    for suffix, filename in (("identity-context-v1", "calibration-qwen06b.jsonl"),
                             ("narrative-only-v2", "calibration-narrative-only-v2.jsonl")):
        artifact = root / f"evaluation/experiments/asrs-maintenance-engine-{suffix}.json"
        expected = json.loads(artifact.read_text(encoding="utf-8"))["results_sha256"]
        assert digest(root / "apps/ai-worker/.runtime" / filename) == expected
        previous[suffix] = expected
    adrs = sorted((root / "docs/adr").glob("adr-*.md"))
    assert len(adrs) == 5
    assert all('status: "Proposed"' in path.read_text(encoding="utf-8") for path in adrs)
    return {"protected_hashes": len(preserved), "baseline_source_hashes": len(sources),
            "previous_results_sha256": previous, "proposed_adrs": len(adrs)}


def verify_results(corpus, path):
    documents = {document.report_id: document for document in [*corpus.development, *corpus.calibration]}
    development = {document.report_id: document for document in corpus.development}
    results = read_results(path)
    uniform_configuration(results)
    identifiers = [result.input.report_id for result in results]
    assert len(set(identifiers)) == len(identifiers)
    counts = Counter()
    examples = []
    selected = {document.report_id for document in corpus.development[:6]}
    selected.add(max(corpus.development, key=lambda document: len(document.narrative)).report_id)
    selected.update(document.report_id for document in corpus.calibration[:3])
    for result in results:
        document = documents[result.input.report_id]
        assert result.input.model_dump() == document_reference(document)
        for neighbor in result.retrieval["cases"]:
            candidate = development[neighbor["report_id"]]
            assert all(neighbor[key] == expected for key, expected in document_reference(candidate).items())
            assert candidate.report_id != document.report_id
            assert candidate.group_id != document.group_id
            assert candidate.narrative_sha256 != document.narrative_sha256
            counts["verified_neighbors"] += 1
        for sequence, attempt in enumerate(result.attempts, 1):
            assert attempt["sequence"] == sequence
            if "response" in attempt:
                response = attempt["response"]
                assert isinstance(response, str)
                assert hashlib.sha256(response.encode("utf-8")).hexdigest() == attempt["output_sha256"]
                counts["verified_raw_responses"] += 1
        if result.published:
            request = AnalysisInput(**document_reference(document), narrative=document.narrative)
            assert validate_proposal(request, result.published).valid
            factors = result.published.factors
            counts["published_factors"] += len(factors)
            counts["publications_with_factors"] += bool(factors)
            counts["extractive_factor_statements"] += sum(factor.statement in document.narrative for factor in factors)
            claims = [result.published.classification, *factors]
            counts["published_evidence_spans"] += sum(len(claim.evidence) for claim in claims)
        if result.input.report_id in selected:
            examples.append({"report_id": result.input.report_id, "status": result.status,
                "published": result.published.model_dump(mode="json") if result.published else None,
                "review_reasons": result.review_reasons, "errors": result.errors})
    return {"results_sha256": digest(path), "results": len(results),
            "states": dict(Counter(result.status for result in results)), **counts,
            "preselected_examples": examples}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, nargs="*", default=[])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    corpus = load_benchmark(root / "evaluation/datasets/asrs-maintenance-v1.json")
    index_path = root / "apps/ai-worker/.runtime/index-v1"
    metadata = json.loads((index_path / "index.json").read_text(encoding="utf-8"))["metadata"]

    class NoInference:
        def __init__(self):
            self.metadata = metadata["embedding"]

        def embed(self, narratives):
            raise AssertionError("Integrity verification must never embed or query")

    index = LocalVectorIndex.load(index_path, NoInference(), corpus.metadata)
    report = {"preservation": verify_preservation(root), "index_sha256": index.metadata["index_sha256"],
        "index_shape": list(index.vectors.shape), "test_queried": False,
        "runs": {path.name: verify_results(corpus, path) for path in args.results}}
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({key: entry for key, entry in report.items() if key != "runs"}, indent=2))
    for name, run in report["runs"].items():
        print(name, json.dumps({key: entry for key, entry in run.items() if key != "preselected_examples"}))


if __name__ == "__main__":
    main()
