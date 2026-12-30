import json
import hashlib
import socket
import subprocess
import sys

import pytest

from hazard_ops.demo import demo_run
from hazard_ops.finops import RateCard
from hazard_ops.release import assess_release, release_requests


@pytest.fixture
def release_results():
    rates = RateCard("USD", "fictional-demo.v1", "1", "2")
    funded, _ = demo_run(release_requests(), "0.0001", rates)
    blocked, _ = demo_run(release_requests(), "0", rates)
    return funded, blocked


def test_release_command_runs_offline_and_records_a_demo_only_decision(tmp_path):
    output = tmp_path / "release"
    process = subprocess.run(
        [sys.executable, "-m", "hazard_ops.release", "--output", str(output)],
        capture_output=True, text=True, timeout=30,
    )
    assert process.returncode == 0, process.stderr
    report = json.loads((output / "release.json").read_text(encoding="utf-8"))
    assert report["decision"] == "pass"
    assert report["scope"] == "synthetic-demo-only"
    assert report["operational_approval"] is False
    assert report["checks"] and all(report["checks"].values())
    assert "hazard_ops/release.py" in report["source_files_sha256"]
    assert "funded-results.json" in report["artifact_files_sha256"]


def test_missing_zero_budget_result_blocks_release(release_results):
    funded, blocked = release_results
    report = assess_release(funded, blocked[:-1])
    assert report["decision"] == "block"
    assert report["checks"]["blocked_complete"] is False


def test_provider_calls_without_budget_block_release(release_results):
    funded, _ = release_results
    report = assess_release(funded, funded)
    assert report["decision"] == "block"
    assert report["checks"]["zero_budget_no_provider_calls"] is False


def test_duplicate_zero_budget_execution_blocks_with_an_auditable_decision(release_results):
    funded, blocked = release_results
    report = assess_release(funded, blocked + [blocked[0]])
    assert report["decision"] == "block"
    assert report["checks"]["blocked_valid_telemetry"] is False


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "evidence", "identity", "swapped"])
def test_corrupt_or_incomplete_funded_run_blocks_release(release_results, mutation):
    funded, blocked = release_results
    funded = [result.model_copy(deep=True) for result in funded]
    if mutation == "missing":
        funded.pop()
    elif mutation == "duplicate":
        funded.append(funded[0])
    elif mutation == "evidence":
        funded[0].published.classification.evidence[0].quote = "Invented quotation."
    elif mutation == "identity":
        funded[0].input.narrative_sha256 = "a" * 64
    else:
        funded[1].input, funded[2].input = funded[2].input, funded[1].input
    assert assess_release(funded, blocked)["decision"] == "block"


def test_command_preserves_existing_evidence_and_artifact_hashes(tmp_path):
    from hazard_ops.release import main

    output = tmp_path / "release"
    assert main(["--output", str(output)]) == 0
    original = (output / "release.json").read_bytes()
    report = json.loads(original)
    for filename, digest in report["artifact_files_sha256"].items():
        assert hashlib.sha256((output / filename).read_bytes()).hexdigest() == digest
    assert main(["--output", str(output)]) == 1
    assert (output / "release.json").read_bytes() == original


def test_command_needs_no_network_and_returns_nonzero_for_a_provider_regression(tmp_path, monkeypatch):
    from hazard_ops.demo import DemoInference
    from hazard_ops.release import main
    from hazard_worker.provider import ProviderError

    def forbid_network(*args, **kwargs):
        raise AssertionError("Release evaluations must stay offline")

    monkeypatch.setattr(socket, "socket", forbid_network)
    assert main(["--output", str(tmp_path / "offline")]) == 0

    def unavailable(*args, **kwargs):
        raise ProviderError("synthetic_timeout")

    monkeypatch.setattr(DemoInference, "generate", unavailable)
    output = tmp_path / "regression"
    assert main(["--output", str(output)]) == 1
    report = json.loads((output / "release.json").read_text(encoding="utf-8"))
    assert report["decision"] == "block"
    assert report["checks"]["demo-completed"] is False
