import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml


WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/phase6-ci.yml"
REQUIRED_JOBS = ("python", "api", "web", "integration")


def execute_gate(tmp_path, results):
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    gate = workflow["jobs"]["demo-release"]
    assert set(gate["needs"]) == set(REQUIRED_JOBS)
    assert gate["if"] == "${{ always() }}"
    run = gate["steps"][0]["run"]
    script = "\n".join(run.splitlines()[1:-1])
    summary = tmp_path / "summary.md"
    process = subprocess.run(
        [sys.executable, "-c", script],
        env=os.environ | {"JOB_RESULTS": json.dumps(results), "GITHUB_STEP_SUMMARY": str(summary)},
        capture_output=True, text=True, timeout=10,
    )
    return process, summary.read_text(encoding="utf-8")


def test_gate_requires_evidence_from_every_component(tmp_path):
    process, summary = execute_gate(tmp_path, {})
    assert process.returncode == 1, process.stderr
    assert "Decision: block" in summary


def test_all_successful_jobs_allow_only_a_demo_release(tmp_path):
    results = {name: {"result": "success"} for name in REQUIRED_JOBS}
    process, summary = execute_gate(tmp_path, results)
    assert process.returncode == 0, process.stderr
    assert "Decision: pass" in summary
    assert "Operational approval: false" in summary


@pytest.mark.parametrize("job", REQUIRED_JOBS)
@pytest.mark.parametrize("outcome", ["failure", "cancelled", "skipped"])
def test_unsuccessful_component_blocks_the_aggregate_gate(tmp_path, job, outcome):
    results = {name: {"result": "success"} for name in REQUIRED_JOBS}
    results[job]["result"] = outcome
    process, summary = execute_gate(tmp_path, results)
    assert process.returncode == 1, process.stderr
    assert "Decision: block" in summary
