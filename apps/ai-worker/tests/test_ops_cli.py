import json

from hazard_ops.cli import main
from test_ops_telemetry import sample_result


def test_telemetry_cli_writes_safe_artifact_and_preserves_existing_file(tmp_path):
    results = tmp_path / "results.jsonl"
    results.write_text(sample_result().model_dump_json() + "\n", encoding="utf-8")
    output = tmp_path / "trace.json"
    arguments = ["telemetry", "--results", str(results), "--output", str(output)]
    assert main(arguments) == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["usage"]["input_tokens"] == 10
    assert "results" in report["input_files_sha256"]
    assert "hazard_ops/telemetry.py" in report["source_files_sha256"]
    original = output.read_bytes()
    assert main(arguments) == 1
    assert output.read_bytes() == original


def test_cli_rejects_ambiguous_duplicate_json_properties(tmp_path, capsys):
    results = tmp_path / "invalid.jsonl"
    results.write_text('{"secret":"PRIVATE", "secret":"SECOND"}\n', encoding="utf-8")
    output = tmp_path / "trace.json"
    assert main(["telemetry", "--results", str(results), "--output", str(output)]) == 1
    assert not output.exists()
    assert "PRIVATE" not in capsys.readouterr().err


def test_demo_runs_whole_graph_with_budget_and_saves_offline_artifacts(tmp_path):
    output = tmp_path / "demo"
    assert main(["demo", "--output", str(output)]) == 0
    evaluation = json.loads((output / "evaluation.json").read_text(encoding="utf-8"))
    assert evaluation["status_counts"] == {"completed": 1, "review_required": 1,
                                           "technical_failure": 1, "missing": 0}
    comparison = json.loads((output / "comparison.json").read_text(encoding="utf-8"))
    assert comparison["runs"][1]["coverage"] == 0
    assert comparison["runs"][1]["cost"]["total_estimate"] == "0"
    assert comparison["runs"][0]["cost"]["total_estimate"] is None
    assert main(["demo", "--output", str(output)]) == 1


def test_cli_handles_invalid_usage_without_exposing_source_content(tmp_path, capsys):
    results = tmp_path / "results.jsonl"
    result = sample_result().model_dump()
    result["attempts"][1]["usage"] = None
    results.write_text(json.dumps(result) + "\n", encoding="utf-8")
    assert main(["telemetry", "--results", str(results), "--output", str(tmp_path / "trace.json")]) == 1
    assert "PRIVATE" not in capsys.readouterr().err
