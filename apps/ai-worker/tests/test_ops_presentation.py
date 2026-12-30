import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest


def test_fixture_command_identifies_synthetic_origin_and_stable_inputs():
    execution = subprocess.run(
        [sys.executable, "-m", "hazard_ops.presentation", "fixture"],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert execution.returncode == 0, execution.stderr
    manifest = json.loads(execution.stdout)
    assert manifest["synthetic"] is True
    assert manifest["real_inference"] is False
    assert manifest["operational_approval"] is False
    assert manifest["source"] == "Original fictional narratives authored for the Hazard presentation"
    assert "ASRS" in manifest["conditions_of_use"]
    assert [case["expected_status"] for case in manifest["cases"]] == ["completed", "review_required"]
    for case in manifest["cases"]:
        payload = case["import"]
        assert payload["source_revision"] == "synthetic-presentation.v1"
        narrative = payload["input"]["narrative"]
        assert "SINTÉTICO" in narrative
        assert payload["input"]["narrative_sha256"] == hashlib.sha256(narrative.encode()).hexdigest()
    repeated = subprocess.run(
        [sys.executable, "-m", "hazard_ops.presentation", "fixture"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    assert repeated.stdout == execution.stdout
    checked_in = Path(__file__).resolve().parents[1] / "examples/presentation"
    assert json.loads((checked_in / "manifest.json").read_text(encoding="utf-8")) == manifest
    for case in manifest["cases"]:
        assert json.loads((checked_in / (case["name"] + ".json")).read_text(encoding="utf-8")) == case["import"]


@pytest.mark.parametrize("base", ["https://example.com", "http://0.0.0.0:8080", "http://user:password@127.0.0.1", "http://127.0.0.1:8080/prefix"])
def test_prepare_refuses_nonlocal_or_credentialled_targets_before_network(base):
    execution = subprocess.run(
        [sys.executable, "-m", "hazard_ops.presentation", "prepare", "--base-url", base],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert execution.returncode != 0
    assert "explicit loopback HTTP origin" in execution.stderr


@pytest.mark.parametrize("seconds", ["nan", "inf", "-1", "61"])
def test_verify_rejects_unbounded_polling_before_network(seconds):
    execution = subprocess.run(
        [sys.executable, "-m", "hazard_ops.presentation", "verify", "--wait-seconds", seconds],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert execution.returncode == 2
    assert "finite and between 0 and 60" in execution.stderr
