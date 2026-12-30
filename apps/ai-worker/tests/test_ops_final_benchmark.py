import hashlib
import json
import socket

import pytest

from hazard_ops.demo import demo_run
from hazard_ops.finops import RateCard
from hazard_ops.release import release_requests


def write_json(path, content):
    path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def historical_bundle(tmp_path):
    bundle = tmp_path / "history"
    bundle.mkdir()
    requests = release_requests()
    rates = RateCard("USD", "ollama-loopback-api-20261227.v1", "0", "0")
    results, _ = demo_run(requests, "1", rates)
    write_json(bundle / "requests.json", [r.model_dump(mode="json") for r in requests])
    write_json(bundle / "labels.json", {r.report_id: "Aircraft" for r in requests})
    classes = ["Human Factors", "Aircraft", "Procedure", "Company Policy", "Documentation",
               "Parts and Tools", "Other Operations"]
    baseline = {"test_evaluated": False, "classes": classes,
                "predictions": [{"accession_number": r.report_id, "group_id": r.group_id,
                                 "target": "Aircraft", "predicted": "Aircraft"} for r in requests]}
    write_json(bundle / "baseline.json", baseline)
    baseline_path = tmp_path / "baseline.json"
    write_json(baseline_path, baseline)
    for name in ("preserved-v3.jsonl", "single.jsonl", "budget.jsonl"):
        selected = results[:2] if name == "budget.jsonl" else results
        (bundle / name).write_text("\n".join(r.model_dump_json() for r in selected), encoding="utf-8")
    manifest = tmp_path / "manifest.json"
    assignments = [{"accession_number": r.report_id, "group_id": r.group_id,
                    "split": "calibration"} for r in requests]
    assignments += [{"accession_number": "held-out", "group_id": "reserved", "split": "test"},
                    {"accession_number": "training", "group_id": "training", "split": "development"}]
    write_json(manifest, {"assignments": assignments, "classes": classes})
    inputs = {name: hashlib.sha256((bundle / name).read_bytes()).hexdigest()
              for name in ("baseline.json", "labels.json", "requests.json", "preserved-v3.jsonl")}
    protocol = {"schema_version": "phase3-local.v1", "test_evaluated": False,
                "cohort": [r.model_dump(exclude={"schema_version", "narrative"}) for r in requests],
                "classes": classes, "inputs": inputs, "protected": {},
                "prices": rates.metadata()}
    write_json(bundle / "protocol.json", protocol)
    return bundle, manifest, baseline_path


def test_reanalysis_keeps_missing_cases_and_never_approves_a_model(historical_bundle):
    from hazard_ops.final_benchmark import audit_bundle

    report = audit_bundle(*historical_bundle)
    assert report["expected"] == 3
    assert report["test_evaluated"] is False
    assert report["operational_approval"] is False
    assert report["arms"]["budget_local"]["evaluation"]["status_counts"]["missing"] == 1
    assert report["arms"]["budget_local"]["evaluation"]["coverage"] == 1 / 3
    assert report["arms"]["tfidf_logistic_regression"]["metrics"]["accuracy"] == 1
    assert report["arms"]["fixed_v3"]["cost"]["cost_per_accepted"] is None
    assert "held-out" not in json.dumps(report)


@pytest.mark.parametrize("mutation", ["hash", "group_overlap", "baseline_group", "duplicate_result", "identity", "evidence"])
def test_corrupt_historical_inputs_are_rejected(historical_bundle, mutation):
    from hazard_ops.final_benchmark import audit_bundle

    bundle, manifest_path, baseline_path = historical_bundle
    if mutation == "hash":
        (bundle / "labels.json").write_text("{}", encoding="utf-8")
    elif mutation == "group_overlap":
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["assignments"][-1]["group_id"] = manifest["assignments"][0]["group_id"]
        write_json(manifest_path, manifest)
    elif mutation == "baseline_group":
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        baseline["predictions"][0]["group_id"] = "wrong-group"
        write_json(baseline_path, baseline)
    else:
        path = bundle / "single.jsonl"
        results = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        if mutation == "duplicate_result":
            results.append(results[0])
        elif mutation == "identity":
            results[0]["input"]["narrative_sha256"] = "0" * 64
        else:
            results[0]["published"]["classification"]["evidence"][0]["quote"] = "Invented citation"
        path.write_text("\n".join(json.dumps(r) for r in results), encoding="utf-8")
    with pytest.raises(ValueError):
        audit_bundle(*historical_bundle)


def test_reanalysis_needs_no_sockets(historical_bundle, monkeypatch):
    from hazard_ops.final_benchmark import audit_bundle

    def forbid_network(*args, **kwargs):
        raise AssertionError("Reanalysis must be offline")

    monkeypatch.setattr(socket, "socket", forbid_network)
    assert audit_bundle(*historical_bundle)["new_model_calls"] == 0


@pytest.mark.parametrize("group", ["reserved", None])
def test_retrieved_reserved_or_self_group_is_rejected(historical_bundle, group):
    from hazard_ops.final_benchmark import audit_bundle

    bundle, _, _ = historical_bundle
    path = bundle / "single.jsonl"
    results = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    results[0]["retrieval"]["cases"] = [{"report_id": "held-out", "group_id": group,
                                       "narrative_sha256": "a" * 64}]
    path.write_text("\n".join(json.dumps(r) for r in results), encoding="utf-8")
    with pytest.raises(ValueError, match="Retrieval"):
        audit_bundle(*historical_bundle)


def test_command_preserves_previous_output_and_records_source_hashes(historical_bundle, tmp_path):
    from hazard_ops.final_benchmark import main

    bundle, manifest, baseline = historical_bundle
    repository = tmp_path / "repository"
    manifest_target = repository / "evaluation/datasets/asrs-maintenance-v1.json"
    baseline_target = repository / "evaluation/experiments/asrs-maintenance-baseline-v1.json"
    protocol_target = repository / "docs/phase-6/benchmark-protocol.md"
    for target, contents in ((manifest_target, manifest.read_bytes()),
                             (baseline_target, baseline.read_bytes()), (protocol_target, b"Predefined audit")):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(contents)
    protocol = json.loads((bundle / "protocol.json").read_text(encoding="utf-8"))
    protocol["protected"]["evaluation/datasets/asrs-maintenance-v1.json"] = hashlib.sha256(manifest.read_bytes()).hexdigest()
    write_json(bundle / "protocol.json", protocol)
    output = tmp_path / "report.json"
    arguments = ["--history", str(bundle), "--repository", str(repository), "--output", str(output)]
    assert main(arguments) == 0
    original = output.read_bytes()
    report = json.loads(original)
    assert report["analysis_protocol_sha256"] == hashlib.sha256(b"Predefined audit").hexdigest()
    assert main(arguments) == 1
    assert output.read_bytes() == original
