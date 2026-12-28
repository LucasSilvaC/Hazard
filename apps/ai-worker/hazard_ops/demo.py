from pathlib import Path

from hazard_ops.cli import source_hashes, write_json
from hazard_ops.comparison import compare
from hazard_ops.costing import estimate_cost
from hazard_ops.evaluation import evaluate, evaluate_agreement, prepare_reviews
from hazard_ops.finops import Budget, BudgetedInference, InferenceCache, OperationsEngine, RateCard
from hazard_ops.judge import prepare_judge_tasks
from hazard_ops.telemetry import summarize
from hazard_worker.contracts import make_input
from hazard_worker.graph import GRAPH_VERSION, AnalysisEngine
from hazard_worker.inference import PROMPT_SHA256, InferenceReply
from hazard_worker.provider import ProviderError


class DemoRetriever:
    metadata = {"kind": "synthetic", "version": "demo.v1"}

    def search(self, request, k=3):
        return []


class DemoInference:
    metadata = {"provider": "synthetic", "model": "demo.v1"}

    def generate(self, request, similar_cases, feedback=None):
        if request.report_id == "demo-failure":
            raise ProviderError("synthetic_timeout")
        determined = request.report_id == "demo-completed"
        return InferenceReply({
            "schema_version": "analysis-proposal.v1", "report_id": request.report_id,
            "narrative_version": request.narrative_version, "narrative_sha256": request.narrative_sha256,
            "disposition": "determined" if determined else "ambiguous",
            "classification": {"label": "Aircraft", "evidence": [{"quote": request.narrative}]} if determined else None,
            "factors": [], "uncertainty_reasons": [] if determined else ["Synthetic ambiguity"],
        }, {"prompt_eval_count": 10, "eval_count": 5})


def demo_run(requests, limit, rate_card):
    budget = Budget(limit, "USD")
    client = BudgetedInference(DemoInference(), budget, rate_card, "0.00003",
        {"graph_version": GRAPH_VERSION, "prompt_sha256": PROMPT_SHA256, "index_version": "demo.v1"},
        cache=InferenceCache())
    engine = OperationsEngine(AnalysisEngine(client, DemoRetriever()))
    results = [engine.run(request) for request in requests]
    telemetry = summarize(results)
    evaluation = evaluate(requests, results, {request.report_id: "Aircraft" for request in requests})
    return results, {"evaluation": evaluation, "telemetry": telemetry,
                     "cost": estimate_cost(telemetry, rate_card), "budget": budget.summary()}


def run_demo(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    requests = [make_input("demo-completed", "demo-g1", "demo.v1", "Panel was loose."),
                make_input("demo-review", "demo-g2", "demo.v1", "The primary problem is unclear."),
                make_input("demo-failure", "demo-g3", "demo.v1", "Synthetic provider failure.")]
    rate_card = RateCard("USD", "fictional-demo.v1", "1", "2")
    results, funded = demo_run(requests, "0.0001", rate_card)
    _, blocked = demo_run(requests, "0", rate_card)
    forms = prepare_reviews(requests, results)
    write_json(directory / "requests.json", [request.model_dump(mode="json") for request in requests])
    write_json(directory / "labels.json", {request.report_id: "Aircraft" for request in requests})
    write_json(directory / "prices.json", rate_card.metadata())
    with (directory / "results.jsonl").open("x", encoding="utf-8", newline="\n") as stream:
        for result in results:
            stream.write(result.model_dump_json() + "\n")
    write_json(directory / "reviews.json", forms)
    write_json(directory / "judge-tasks.json", prepare_judge_tasks(forms))
    write_json(directory / "agreement.json", evaluate_agreement(forms, [], []))
    write_json(directory / "human-ratings.json", [])
    write_json(directory / "judge-ratings.json", [])
    runs = [{"name": "synthetic-funded", **funded}, {"name": "synthetic-no-budget", **blocked}]
    for name, content in funded.items():
        write_json(directory / f"{name}.json", content)
    write_json(directory / "runs.json", runs)
    write_json(directory / "comparison.json", compare(runs))
    write_json(directory / "demo.json", {"execution_kind": "synthetic", "real_api_calls": 0,
        "prices": "Fictional; not a provider price quotation", "phase_2_results_read": False,
        "phase_3_closed": False, "source_files_sha256": source_hashes(),
        "files": sorted(path.name for path in directory.iterdir())})
