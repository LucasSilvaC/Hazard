import argparse
import copy
import hashlib
import json
import platform
import sys
from importlib.metadata import version
from pathlib import Path

from hazard_ops.cli import read_json, read_records, reject_duplicate_keys, source_hashes, write_json
from hazard_ops.comparison import compare
from hazard_ops.costing import estimate_cost
from hazard_ops.evaluation import evaluate
from hazard_ops.finops import RateCard
from hazard_ops.telemetry import fingerprint, summarize
from hazard_worker.benchmark import load_baseline, score_predictions, uniform_configuration
from hazard_worker.contracts import AnalysisResult, make_input
from hazard_worker.corpus import document_reference, load_benchmark
from scripts.run_local_experiment import protocol_file


ARM_FILES = {"fixed_v3": "preserved-v3.jsonl", "single_call": "single.jsonl",
             "budget_local": "budget.jsonl"}
ACCEPTANCE = ("Published analysis with specialist identity and justification, fidelity/support/uncertainty=2, "
              "relevance=2 when retrieval applies; completed alone is not acceptance")
LIMITATIONS = [
    "Descriptive historical calibration only, already observed; final test remains reserved.",
    "One execution and seed; no estimate of between-run variation, superiority or causal savings.",
    "Historical node-boundary latency is not contemporaneous or end-to-end latency.",
    "New arms and judge share the local server concurrently; observed latency includes contention.",
    "Missing results remain errors over all 418 cases; zero scores without submissions are not observed model quality.",
    "Costs, tokens and latency of partial arms cover received records only, not the complete planned 418 cases.",
    "Local API token prices are zero; hardware, energy, depreciation and embedding use remain unmeasured.",
    "No human ratings loaded: zero observed acceptances is not evidence of zero acceptable analyses.",
    "Factor/relevance annotations and confirmed independent judge calibration remain unavailable.",
]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_inputs(root, directory):
    corpus = load_benchmark(root / "evaluation/datasets/asrs-maintenance-v1.json")
    requests = read_records(directory / "requests.json")
    labels = read_json(directory / "labels.json")
    expected = [make_input(document.report_id, document.group_id, document.narrative_version,
                           document.narrative).model_dump(mode="json") for document in corpus.calibration]
    if len(expected) != 418 or requests != expected:
        raise ValueError("Requests must match the full ordered 418-case calibration cohort")
    if labels != {identifier: reference["target"] for identifier, reference in corpus.references.items()}:
        raise ValueError("Reference labels differ from the preserved calibration cohort")
    originals = {"baseline.json": root / "evaluation/experiments/asrs-maintenance-baseline-v1.json",
                 "preserved-v3.jsonl": root / "apps/ai-worker/.runtime/calibration-functional-v3.jsonl"}
    for name, original in originals.items():
        if sha256(directory / name) != sha256(original):
            raise ValueError("Preserved artifact copy differs from its original")
    baseline, baseline_hash = load_baseline(corpus, directory / "baseline.json")
    return corpus, requests, labels, baseline, baseline_hash


def baseline_evaluation(corpus, baseline, baseline_hash, cohort_sha256):
    identifiers = [document.report_id for document in corpus.calibration]
    targets = [corpus.references[identifier]["target"] for identifier in identifiers]
    predictions = [baseline[identifier]["predicted"] for identifier in identifiers]
    configuration = {"kind": "preserved_tfidf_logistic_regression", "artifact_sha256": baseline_hash,
                     "manifest_sha256": corpus.metadata["manifest_sha256"]}
    return {"schema_version": "phase-3-baseline-evaluation.v1", "expected": len(identifiers),
            "submitted": len(predictions), "status": "complete", "classes": corpus.classes,
            "cohort_sha256": cohort_sha256, "configuration_sha256": fingerprint(configuration),
            "execution_ids": [], "metrics": score_predictions(targets, predictions, corpus.classes),
            "coverage": 1, "status_counts": {"predicted": len(predictions), "missing": 0},
            "coverage_scope": "Class prediction coverage; not completed analysis or human acceptance",
            "provenance": configuration, "telemetry_status": "not_observed_not_reconstructed"}


def validate_protocol(root, directory, protocol, corpus, rate_card):
    if (protocol.get("schema_version") != "phase3-local.v1"
            or protocol.get("cohort") != [document_reference(document) for document in corpus.calibration]
            or protocol.get("classes") != corpus.classes or protocol.get("prices") != rate_card.metadata()):
        raise ValueError("Protocol cohort, taxonomy or prices differ")
    for filename, digest in protocol["inputs"].items():
        path = (directory / filename).resolve()
        if path.parent != directory.resolve() or sha256(path) != digest:
            raise ValueError("Protocol input hash differs")
    for section in ("sources", "protected"):
        for filename, digest in protocol[section].items():
            path = protocol_file(root, filename, section).resolve()
            if not path.is_relative_to(root) or sha256(path) != digest:
                raise ValueError("Protocol source or protected hash differs")


def snapshot_results(path):
    if not path.exists():
        return [], {"status": "absent"}
    observed = path.read_bytes()
    boundary = observed.rfind(b"\n") + 1
    complete = observed[:boundary]
    results = [json.loads(line, object_pairs_hook=reject_duplicate_keys)
               for line in complete.decode("utf-8").splitlines() if line.strip()]
    return results, {"status": "complete_line_prefix", "bytes": len(complete),
                     "sha256": hashlib.sha256(complete).hexdigest(), "records": len(results),
                     "incomplete_tail_bytes_ignored": len(observed) - boundary,
                     "scope": "Exact complete-line prefix consumed; source may continue growing"}


def registered_provenance(directory, arm, results, protocol_hash, expected):
    if not results:
        return {}
    actual = uniform_configuration([AnalysisResult.model_validate(result) for result in results])
    if actual != expected:
        raise ValueError("Result provenance differs from registered experiment")
    prefix = {"single_call": "single", "budget_local": "budget"}[arm]
    starts = sorted(directory.glob(f"{prefix}-*-start.json"))
    if not starts:
        raise ValueError("New result arm requires a registered start")
    for path in starts:
        registration = read_json(path)
        if registration.get("provenance") != expected:
            raise ValueError("Segment start provenance differs from registered experiment")
        if registration.get("protocol_sha256") != protocol_hash:
            raise ValueError("Segment start protocol differs from registered experiment")
    return {path.name: sha256(path) for path in starts}


def validate_frozen_provenance(provenance, frozen, baseline_hash):
    if any(provenance.get(field) != frozen[field] for field in (
            "graph_version", "prompt_version", "prompt_sha256")):
        raise ValueError("Fixed graph provenance differs from frozen v3 protocol")
    settings = frozen["configuration"]
    inference = provenance["inference_config"]
    expected = settings["inference"] | {"generation": settings["generation"], "think": False,
                "endpoint": settings["base_url"], "timeout_seconds": settings["timeout_seconds"]}
    if (provenance["graph_config"] != settings["graph"]
            or any(inference.get(key) != value for key, value in expected.items())
            or provenance["index"].get("index_sha256") != frozen["index_sha256"]
            or any(provenance["index"].get("embedding", {}).get(key) != value
                   for key, value in settings["embedding"].items())
            or baseline_hash != frozen["baseline_sha256"]):
        raise ValueError("Model, index, parameters or baseline differ from frozen v3 protocol")


def planned_provenances(fixed, protocol):
    single = copy.deepcopy(fixed)
    single.update(graph_version="hazard-single-call.v1",
                  graph_config={"max_corrections": 0, "provider_retries": 0, "retrieval_k": 0},
                  index={"kind": "none", "version": "single-call.v1"})
    budget = copy.deepcopy(fixed)
    budget["graph_version"] += "+budget-local.v1"
    budget["graph_config"]["operations_policy"] = "budget-local.v1"
    budget["inference_config"]["operations"] = {
        "policy_version": "budget-local.v1", "per_call_cap": protocol["budget"]["per_call_cap"],
        "rate_card": protocol["prices"], "budget_limit": protocol["budget"]["limit"],
        "namespace": {"graph_version": fixed["graph_version"], "prompt_sha256": fixed["prompt_sha256"],
                      "index_version": fixed["index"]["index_sha256"]}, "cache_enabled": True}
    return {"single_call": single, "budget_local": budget}


def build_reports(root, directory):
    protocol = read_json(directory / "protocol.json")
    corpus, requests, labels, baseline, baseline_hash = validate_inputs(root, directory)
    rate_card = RateCard("USD", "ollama-loopback-api-20261227.v1", "0", "0")
    validate_protocol(root, directory, protocol, corpus, rate_card)
    frozen_path = root / "evaluation/experiments/asrs-maintenance-engine-functional-v3-protocol.json"
    frozen = read_json(frozen_path)
    if read_json(directory / "config.json") != frozen["configuration"]:
        raise ValueError("Local configuration differs from frozen v3 protocol")
    reports = {}
    runs = []
    snapshots = {}
    start_inputs = {}
    planned = {}
    for name, filename in ARM_FILES.items():
        path = directory / filename
        results, snapshots[filename] = snapshot_results(path)
        if name == "fixed_v3":
            fixed = uniform_configuration([AnalysisResult.model_validate(result) for result in results])
            validate_frozen_provenance(fixed, frozen, baseline_hash)
            planned = planned_provenances(fixed, protocol)
        else:
            start_inputs.update(registered_provenance(directory, name, results,
                                sha256(directory / "protocol.json"), planned[name]))
        evaluation = evaluate(requests, results, labels)
        reports[f"{name}-evaluation.json"] = evaluation
        run = {"name": name, "evaluation": evaluation}
        if results:
            telemetry = summarize(results)
            cost = estimate_cost(telemetry, rate_card)
            reports[f"{name}-telemetry.json"] = telemetry
            reports[f"{name}-cost.json"] = cost
            run.update(telemetry=telemetry, cost=cost)
        runs.append(run)
    cohort = runs[0]["evaluation"]["cohort_sha256"]
    baseline_report = baseline_evaluation(corpus, baseline, baseline_hash, cohort)
    reports["baseline-evaluation.json"] = baseline_report
    runs.insert(0, {"name": "tfidf_logistic_regression", "evaluation": baseline_report})
    comparison = compare(runs)
    baseline_f1 = baseline_report["metrics"]["macro_f1"]
    fixed_f1 = runs[1]["evaluation"]["metrics"]["macro_f1"]
    for row, run in zip(comparison["runs"], runs, strict=True):
        row["status_counts"] = run["evaluation"]["status_counts"]
        row["execution_status"] = "not_started" if not row["submitted"] else row["status"]
        row["metrics_scope"] = ("Full-cohort missing-output scoring, no observed predictions"
                                if not row["submitted"] else "Full-cohort descriptive classification")
        row["macro_f1_delta_vs_baseline"] = row["metrics"]["macro_f1"] - baseline_f1 if row["submitted"] else None
        row["macro_f1_delta_vs_fixed_v3"] = row["metrics"]["macro_f1"] - fixed_f1 if row["submitted"] else None
        row["accepted_count_observed"] = 0
        row["acceptance_status"] = "not_assessed"
        row["acceptance_criterion_proposed"] = ACCEPTANCE
        row["cost_per_accepted"] = None
        row["hardware_energy_depreciation_cost"] = None
        row["embedding_cost"] = None
        row["judge_cost"] = None
    inputs = {name: sha256(directory / name) for name in (
        "protocol.json", "requests.json", "labels.json", "baseline.json", "config.json")}
    inputs.update({name: snapshot["sha256"] for name, snapshot in snapshots.items() if "sha256" in snapshot})
    inputs.update(start_inputs)
    inputs["repository/evaluation/experiments/asrs-maintenance-engine-functional-v3-protocol.json"] = sha256(frozen_path)
    codes = source_hashes() | {"scripts/report_experiment.py": sha256(Path(__file__))}
    comparison.update(protocol_sha256=inputs["protocol.json"], input_files_sha256=inputs,
                      result_input_snapshots=snapshots,
                      source_files_sha256=codes, protocol_content_sha256=fingerprint(protocol),
                      limitations=LIMITATIONS, final_test_evaluated=False,
                      calibration_status="not_established", judge_used_to_select_version=False,
                      environment={"python": platform.python_version(),
                                   "packages": {name: version(name) for name in (
                                       "langgraph", "pydantic", "numpy", "scikit-learn")}})
    reports["comparison.json"] = comparison
    return reports, comparison


def display(number, digits=6):
    return "indisponível" if number is None else f"{number:.{digits}f}"


def render_markdown(comparison, reports):
    lines = ["# Comparação local da fase 3", "",
             "Resultados descritivos na mesma coorte histórica de 418 relatos e sete classes. "
             "O teste final permanece reservado. A fase 3 continua aberta.", "",
             "| Braço | Recebidos | Macro F1 | Accuracy | Cobertura | Estados |",
             "| --- | ---: | ---: | ---: | ---: | --- |"]
    for row in comparison["runs"]:
        metrics = row["metrics"] if row["submitted"] else {}
        states = ", ".join(f"{state}={count}" for state, count in row["status_counts"].items())
        lines.append(f"| {row['name']} | {row['submitted']}/418 | {display(metrics.get('macro_f1'))} | "
                     f"{display(metrics.get('accuracy'))} | {row['coverage']:.4%} | {states} |")
    lines += ["", "No baseline, cobertura mede predições de classe; nos modelos, publicações mecanicamente "
              "válidas. Nenhuma das duas medidas representa aceite humano.", "",
              "| Braço | Tokens entrada/saída conhecidos | p50 / p95 nós (s) | Soma nós (s) | "
              "Subtotal API USD | Total API estimado USD | Uso desconhecido | Cache | Bloqueios |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in comparison["runs"]:
        usage, latency, cost = row["usage"], row["latency"], row["cost"]
        tokens = f"{usage['input_tokens']}/{usage['output_tokens']}" if usage is not None else "indisponível"
        times = (f"{display(latency['p50_seconds'], 3)} / {display(latency['p95_seconds'], 3)}"
                 if latency is not None else "indisponível")
        lines.append(f"| {row['name']} | {tokens} | {times} | "
                     f"{display(latency['sum_seconds'], 3) if latency else 'indisponível'} | "
                     f"{cost.get('known_subtotal', 'indisponível')} | "
                     f"{cost.get('total_estimate') if cost.get('total_estimate') is not None else 'indisponível'} | "
                     f"{cost.get('unknown_attempts', 'indisponível')} | {cost.get('cache_hits', 'indisponível')} | "
                     f"{cost.get('blocked_calls', 'indisponível')} |")
    lines += ["", "Preço de tokens da API Ollama local: USD 0; isto não mede custo econômico total. "
              "Custo por análise aceita indisponível em todos os braços: sem julgamentos humanos carregados, "
              "há zero aceites observados. Embeddings, juiz, hardware, energia e depreciação não monetizados.", ""]
    for row in comparison["runs"]:
        metrics = row["metrics"]
        lines += [f"## {row['name']}", "",
                  "Métricas no denominador integral; ausências, revisões e falhas contam como erro.", ""]
        if not row["submitted"]:
            lines += ["Nenhuma predição recebida. Os zeros abaixo representam somente ausências; "
                      "não são desempenho observado do modelo.", ""]
        lines += ["| Classe | Precisão | Revocação | F1 | Suporte |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        for label, score in metrics["per_class"].items():
            lines.append(f"| {label} | {display(score['precision'])} | {display(score['recall'])} | "
                         f"{display(score['f1'])} | {score['support']} |")
        columns = metrics["confusion_columns"]
        lines += ["", "Matriz: referências nas linhas, predições nas colunas.", "",
                  "| Referência | " + " | ".join(columns) + " |",
                  "| --- | " + " | ".join("---:" for _ in columns) + " |"]
        for label, counts in zip(comparison["classes"], metrics["confusion_matrix"], strict=True):
            lines.append("| " + label + " | " + " | ".join(str(count) for count in counts) + " |")
        telemetry = reports.get(f"{row['name']}-telemetry.json")
        if telemetry is not None:
            errors = sum(execution["errors"] for execution in telemetry["executions"])
            lines += ["", f"Operações registradas: `{json.dumps(telemetry['calls'], sort_keys=True)}`. "
                      f"Erros, inclusive recuperados: {errors}. "
                      f"Tentativas de inferência com uso desconhecido: "
                      f"{telemetry['inference_attempts_with_unknown_usage']}."]
        lines.append("")
    lines += ["## Limitações", "", *(f"- {limitation}" for limitation in comparison["limitations"]),
              "", "Juiz não calibrado; nenhuma versão escolhida por suas notas. "
              "Todos os ADRs permanecem Proposed.", "",
              f"Coorte SHA-256: `{comparison['cohort_sha256']}`.",
              f"Protocolo SHA-256: `{comparison['protocol_sha256']}`.",
              "Hashes de entradas e fontes e detalhes das medições: `comparison.json`.", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Reproduz offline relatórios locais da fase 3")
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.output.exists():
            raise ValueError("Output directory must be new")
        root = Path(__file__).resolve().parents[3]
        reports, comparison = build_reports(root, args.directory)
        markdown = render_markdown(comparison, reports)
        args.output.mkdir(parents=True, exist_ok=False)
        for filename, report in reports.items():
            write_json(args.output / filename, report)
        with (args.output / "report.md").open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(markdown)
        outputs = {path.name: sha256(path) for path in sorted(args.output.iterdir()) if path.is_file()}
        write_json(args.output / "manifest.json", {"schema_version": "phase3-report-manifest.v1",
                   "input_files_sha256": comparison["input_files_sha256"],
                   "source_files_sha256": comparison["source_files_sha256"], "output_files_sha256": outputs})
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(f"Report failed ({type(error).__name__}); verify local inputs and use a new output path.",
              file=sys.stderr)
        return 1
    print(json.dumps({"status": "reproduced", "arms": len(comparison["runs"]),
                      "expected": comparison["expected"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
