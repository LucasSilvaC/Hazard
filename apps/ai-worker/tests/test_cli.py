import hashlib
import json
from types import SimpleNamespace

import pytest

from hazard_worker.cli import main, validate_queries
from hazard_worker.contracts import make_input
from hazard_worker.corpus import load_benchmark
from test_benchmark import CLASSES, synthetic_result


def test_cli_refuses_final_test_identity_or_related_group_before_inference():
    corpus = SimpleNamespace(metadata={"test_report_ids": ["reserved"], "test_group_ids": ["reserved-group"]})
    for report_id, group_id in [("reserved", "different"), ("new-report", "reserved-group")]:
        request = make_input(report_id, group_id, "v1", "A reserved narrative.")
        with pytest.raises(ValueError, match="reserved"):
            validate_queries(corpus, [request])


def test_schema_command_runs_without_models_or_network(tmp_path):
    assert main(["schemas", "--output", str(tmp_path)]) == 0
    assert {path.name for path in tmp_path.glob("*.json")} == {
        "analysis-input.v1.json", "analysis-proposal.v1.json", "analysis-result.v1.json"}


def test_score_command_preserves_model_index_and_data_provenance(tmp_path):
    from hazard_eval.partition import build_partition

    rows = [{"accession_number": str(index), "group_id": str(index),
             "narrative": f"Synthetic report number{index}.", "primary_problem": CLASSES[index % 7],
             "reporter_functions": ["Technician"], "anomalies": []} for index in range(35)]
    clean = tmp_path / "clean.jsonl"
    clean.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    source = tmp_path / "source.json"
    source.write_text(json.dumps({"name": "synthetic", "files": {"clean": {
        "path": clean.name, "records": len(rows), "sha256": hashlib.sha256(clean.read_bytes()).hexdigest()}}}), encoding="utf-8")
    taxonomy = tmp_path / "taxonomy.json"
    taxonomy.write_text(json.dumps({"name": "synthetic-v0", "classes": CLASSES,
                                    "mapping": {label: label for label in CLASSES}}), encoding="utf-8")
    manifest = tmp_path / "partition.json"
    build_partition(source, taxonomy, manifest)
    corpus = load_benchmark(manifest)
    baseline = tmp_path / "baseline.json"
    baseline.write_text(json.dumps({"classes": CLASSES, "test_evaluated": False,
        "reproducibility": {"manifest_sha256": corpus.metadata["manifest_sha256"]},
        "predictions": [{"accession_number": document.report_id, "group_id": document.group_id,
            "target": corpus.references[document.report_id]["target"], "predicted": "Aircraft", "majority": "Aircraft"}
            for document in corpus.calibration]}), encoding="utf-8")
    results = tmp_path / "results.jsonl"
    results.write_text("".join(synthetic_result(document).model_dump_json() + "\n"
                               for document in corpus.calibration), encoding="utf-8")
    output = tmp_path / "score.json"
    assert main(["score", "--manifest", str(manifest), "--results", str(results),
                 "--baseline", str(baseline), "--output", str(output), "--report", str(tmp_path / "score.md")]) == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    provenance = report["reproducibility"]
    assert provenance["manifest_sha256"] == corpus.metadata["manifest_sha256"]
    assert provenance["baseline_sha256"] == hashlib.sha256(baseline.read_bytes()).hexdigest()
    assert provenance["configuration"]["inference_config"]["provider"] == "synthetic_test_double"
    assert provenance["configuration"]["index"] == {"id": "synthetic-index"}
    assert "source_sha256" in provenance
    assert report["execution_kind"] == "synthetic"
