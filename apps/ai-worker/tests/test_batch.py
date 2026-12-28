import json

import pytest

from hazard_worker.batch import run_batch
from hazard_worker.contracts import make_input
from hazard_worker.graph import AnalysisEngine
from test_graph import SyntheticInference, SyntheticRetriever, proposal


def test_batch_persists_each_result_and_resume_does_not_repeat_completed_work(tmp_path):
    request = make_input("synthetic-1", "g1", "v1", "Panel was loose.")
    engine = AnalysisEngine(SyntheticInference([proposal(request)]), SyntheticRetriever())
    output = tmp_path / "results.jsonl"
    first = run_batch(engine, [request], output)
    assert len(first) == 1
    assert first[0].status == "completed"
    saved = output.read_bytes()
    resumed = run_batch(AnalysisEngine(SyntheticInference([]), SyntheticRetriever()), [request], output, resume=True)
    assert len(resumed) == 1
    assert output.read_bytes() == saved


@pytest.mark.parametrize("mutation", ["configuration", "narrative", "evidence"])
def test_resume_rejects_incompatible_saved_results_without_rewriting_them(tmp_path, mutation):
    request = make_input("synthetic-1", "g1", "v1", "Panel was loose.")
    engine = AnalysisEngine(SyntheticInference([proposal(request)]), SyntheticRetriever())
    output = tmp_path / "results.jsonl"
    run_batch(engine, [request], output)
    saved = json.loads(output.read_text(encoding="utf-8"))
    if mutation == "configuration":
        saved["prompt_sha256"] = "0" * 64
    elif mutation == "narrative":
        saved["input"]["group_id"] = "other-group"
    else:
        saved["published"]["classification"]["evidence"][0]["quote"] = "Fabricated quote."
    output.write_text(json.dumps(saved) + "\n", encoding="utf-8")
    before = output.read_bytes()
    with pytest.raises(ValueError, match="differs|evidence"):
        run_batch(AnalysisEngine(SyntheticInference([]), SyntheticRetriever()), [request], output, resume=True)
    assert output.read_bytes() == before
