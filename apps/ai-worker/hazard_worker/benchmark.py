import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import get_args
from urllib.parse import urlparse

from hazard_worker.contracts import AnalysisInput, AnalysisResult, PrimaryProblem
from hazard_worker.corpus import document_reference
from hazard_worker.validation import validate_proposal


ABSTAIN = "__abstain__"


def score_predictions(targets, predictions, classes):
    columns = classes + [ABSTAIN]
    matrix = [[0] * len(columns) for _ in classes]
    for target, prediction in zip(targets, predictions, strict=True):
        matrix[classes.index(target)][columns.index(prediction)] += 1
    per_class = {}
    for index, label in enumerate(classes):
        true_positive = matrix[index][index]
        support = sum(matrix[index])
        predicted = sum(row[index] for row in matrix)
        precision = true_positive / predicted if predicted else 0
        recall = true_positive / support if support else 0
        f1 = 2 * true_positive / (predicted + support) if predicted + support else 0
        per_class[label] = {"precision": precision, "recall": recall, "f1": f1, "support": support}
    return {"macro_f1": sum(score["f1"] for score in per_class.values()) / len(classes),
        "accuracy": sum(matrix[index][index] for index in range(len(classes))) / len(targets),
        "per_class": per_class, "confusion_matrix": matrix, "confusion_columns": columns}


def validate_results(corpus, results):
    documents = {document.report_id: document for document in corpus.calibration}
    indexed = {}
    for raw in results:
        result = AnalysisResult.model_validate(raw.model_dump() if isinstance(raw, AnalysisResult) else raw)
        identifier = result.input.report_id
        if identifier not in documents:
            raise ValueError("Only calibration results may be evaluated.")
        if identifier in indexed:
            raise ValueError("A duplicate calibration result was submitted.")
        if result.input.model_dump() != document_reference(documents[identifier]):
            raise ValueError("Result identity differs from the exact calibration narrative.")
        if result.status == "completed":
            request = AnalysisInput(**document_reference(documents[identifier]), narrative=documents[identifier].narrative)
            if not validate_proposal(request, result.published).valid:
                raise ValueError("Published evidence failed revalidation against the calibration narrative.")
        indexed[identifier] = result
    return indexed


def load_baseline(corpus, baseline_path):
    encoded = Path(baseline_path).read_bytes()
    baseline = json.loads(encoded)
    if not isinstance(baseline, dict) or not isinstance(baseline.get("predictions"), list):
        raise ValueError("The baseline artifact must contain a predictions array.")
    if baseline.get("classes") != corpus.classes or baseline.get("test_evaluated") is not False:
        raise ValueError("The baseline taxonomy or held-out protocol differs.")
    if baseline.get("reproducibility", {}).get("manifest_sha256") != corpus.metadata["manifest_sha256"]:
        raise ValueError("The baseline partition manifest differs.")
    indexed = {}
    for prediction in baseline.get("predictions", []):
        if not isinstance(prediction, dict):
            raise ValueError("The baseline predictions must be objects.")
        identifier = prediction.get("accession_number")
        if identifier in indexed or identifier not in corpus.references:
            raise ValueError("The baseline contains duplicate or non-calibration predictions.")
        if any(prediction.get(field) != corpus.references[identifier][field] for field in ("group_id", "target")):
            raise ValueError("The baseline reference group or target differs.")
        if any(prediction.get(field) not in corpus.classes for field in ("predicted", "majority")):
            raise ValueError("The baseline contains a prediction outside the taxonomy.")
        indexed[identifier] = prediction
    if set(indexed) != set(corpus.references):
        raise ValueError("The baseline does not cover the exact calibration set.")
    return indexed, hashlib.sha256(encoded).hexdigest()


def validate_corpus(corpus):
    if corpus.classes != list(get_args(PrimaryProblem)):
        raise ValueError("Calibration requires the seven unchanged taxonomy v0 classes.")
    identifiers = [document.report_id for document in corpus.calibration]
    if not identifiers or len(set(identifiers)) != len(identifiers) or set(identifiers) != set(corpus.references):
        raise ValueError("Calibration documents and references must match exactly once.")
    if any(reference["target"] not in corpus.classes for reference in corpus.references.values()):
        raise ValueError("Calibration target lies outside taxonomy v0.")
    if any(corpus.references[document.report_id]["group_id"] != document.group_id for document in corpus.calibration):
        raise ValueError("Calibration reference group differs from its narrative.")


def execution_configuration(result):
    configuration = {field: getattr(result, field) for field in (
        "graph_version", "graph_config", "prompt_version", "prompt_sha256", "inference_config")}
    if not isinstance(result.retrieval.get("index"), dict):
        raise ValueError("Result configuration must identify its retrieval index.")
    return configuration | {"index": result.retrieval["index"]}


def uniform_configuration(results):
    configuration = None
    for result in results:
        candidate = execution_configuration(result)
        if configuration is not None and candidate != configuration:
            raise ValueError("Results with different configurations cannot be pooled.")
        configuration = candidate
    return configuration


def execution_kind(configuration):
    inference = configuration["inference_config"] if configuration else {}
    if "synthetic" in inference.get("provider", ""):
        return "synthetic"
    endpoint = urlparse(inference.get("endpoint", ""))
    if inference.get("provider") == "ollama" and endpoint.hostname in {"localhost", "127.0.0.1", "::1"}:
        return "real_local_inference"
    return "unverified" if configuration else "unavailable"


def operation_summary(results):
    review_reasons = Counter()
    errors = Counter()
    calls = Counter({"inference_attempts": 0, "successful_inference_responses": 0, "retrieval_attempts": 0, "correction_cycles": 0})
    usage = Counter()
    for result in results:
        review_reasons.update(set(result.review_reasons))
        errors.update(error.get("code", "unspecified") for error in result.errors)
        for attempt in result.attempts:
            node = attempt.get("node")
            if node == "infer":
                calls["inference_attempts"] += 1
                calls["successful_inference_responses"] += attempt.get("outcome") == "success"
                usage.update({key: count for key, count in attempt.get("usage", {}).items() if type(count) in (int, float)})
            elif node == "retrieve":
                calls["retrieval_attempts"] += 1
            elif node == "correct":
                calls["correction_cycles"] += 1
    return {"review_reasons": dict(sorted(review_reasons.items())), "error_counts": dict(sorted(errors.items())),
        "calls": dict(calls), "usage": dict(sorted(usage.items())),
        "usage_scope": "Provider-returned inference usage only; embedding HTTP calls and failed-call usage may be unavailable."}


def evaluate_results(corpus, results, baseline_path):
    validate_corpus(corpus)
    baseline, baseline_hash = load_baseline(corpus, baseline_path)
    indexed = validate_results(corpus, results)
    configuration = uniform_configuration(indexed.values())
    targets = [corpus.references[document.report_id]["target"] for document in corpus.calibration]
    predictions = []
    statuses = []
    for document in corpus.calibration:
        result = indexed.get(document.report_id)
        statuses.append(result.status if result else "missing")
        predictions.append(result.published.classification.label if result and result.status == "completed" else ABSTAIN)
    completed = statuses.count("completed")
    metrics = score_predictions(targets, predictions, corpus.classes) if indexed else None
    baselines = {name: score_predictions(targets, [baseline[document.report_id][field] for document in corpus.calibration], corpus.classes)
        for name, field in (("logistic_regression", "predicted"), ("majority", "majority"))}
    kind = execution_kind(configuration)
    return {"schema_version": "phase-2-benchmark.v1",
        "status": "complete" if len(indexed) == len(targets) else "partial" if indexed else "blocked",
        "execution_kind": kind, "scope": corpus.metadata.get("scope", "historical_calibration"),
        "test_evaluated": False, "classes": corpus.classes,
        "sample_counts": {"expected_calibration": len(targets), "submitted_results": len(indexed),
            **{key: corpus.metadata["counts"][key] for key in ("development", "test") if key in corpus.metadata.get("counts", {})}},
        "engine": {"metrics": metrics,
        "coverage": {"completed": completed, "total": len(targets), "rate": completed / len(targets)},
        "status_counts": {status: statuses.count(status) for status in ("completed", "review_required", "technical_failure", "missing")},
        **operation_summary(indexed.values())},
        "cost": {"local_api_charges_usd": 0 if kind == "real_local_inference" else None,
            "hardware_cost": "not_monetized", "scope": "Local Ollama execution only; synthetic or unverified runs have no measured API cost."},
        "predictions": [{"report_id": document.report_id, "group_id": document.group_id,
            "narrative_version": document.narrative_version, "narrative_sha256": document.narrative_sha256,
            "target": targets[index], "predicted": predictions[index], "status": statuses[index],
            "baseline_predicted": baseline[document.report_id]["predicted"], "majority": baseline[document.report_id]["majority"]}
            for index, document in enumerate(corpus.calibration)],
        "baseline": baselines,
        "comparison": {"macro_f1_delta_vs_logistic_regression": metrics["macro_f1"] - baselines["logistic_regression"]["macro_f1"],
            "macro_f1_delta_vs_majority": metrics["macro_f1"] - baselines["majority"]["macro_f1"]} if metrics else None,
        "reproducibility": {"baseline_sha256": baseline_hash, "manifest_sha256": corpus.metadata["manifest_sha256"],
            "configuration": configuration}}


def render_report(report):
    counts = report["sample_counts"]
    engine = report["engine"]
    coverage = engine["coverage"]
    lines = ["# Motor de IA — problema principal ASRS", "",
        "Comparação descritiva com o problema principal histórico; não mede causa raiz, severidade ou segurança operacional.", "",
        f"Estado da execução: **{report['status']}**. Calibração esperada: **{counts['expected_calibration']}**; resultados recebidos: **{counts['submitted_results']}**. O teste final permanece reservado, sem inferência ou métricas.", ""]
    if report["execution_kind"] == "synthetic" or report["scope"] == "synthetic":
        lines += ["Execução sintética: verifica a infraestrutura; não demonstra qualidade em narrativas reais nem valida sustentação semântica ou relevância da recuperação.", ""]
    elif report["execution_kind"] != "real_local_inference":
        lines += ["A proveniência não demonstra integração real local de inferência.", ""]
    if report["status"] == "partial":
        lines += ["Execução parcial: resultados ausentes contam como abstenções. Esta execução não demonstra a conclusão da fase 2.", ""]
    elif report["status"] == "blocked":
        lines += ["Execução bloqueada: nenhum resultado do motor foi recebido; métricas do motor e diferenças com o baseline não foram calculadas.", ""]
    lines += [f"Cobertura de conclusões mecanicamente válidas: **{coverage['completed']}/{coverage['total']} ({coverage['rate']:.2%})**. Revisão, falha técnica e ausência contam como abstenção, sem remoção do denominador.", ""]
    if coverage["completed"] == 0:
        lines += ["Sem conclusões publicadas, esta execução não demonstra classificação ou extração útil. A fase 2 permanece aberta, mesmo quando o lote está completo. Integração e controles técnicos não substituem esse critério funcional.", ""]
    lines += render_metrics(report)
    lines += ["## Estados e operações", "", "| Estado | Relatos |", "| --- | ---: |"]
    lines += [f"| {status} | {count} |" for status, count in engine["status_counts"].items()]
    lines += ["", f"Tentativas de inferência no grafo: **{engine['calls']['inference_attempts']}**; respostas do provedor: **{engine['calls']['successful_inference_responses']}**; tentativas de recuperação: **{engine['calls']['retrieval_attempts']}**; ciclos de correção: **{engine['calls']['correction_cycles']}**.",
        "", "Uso retornado pelo provedor: `" + json.dumps(engine["usage"], sort_keys=True) + "`. Uso não retornado em falhas e número de chamadas HTTP de embeddings não são inferidos a partir dos nós do grafo.", ""]
    for heading, counts_by_reason in (("Motivos de revisão", engine["review_reasons"]), ("Erros técnicos, inclusive recuperados", engine["error_counts"])):
        lines += [f"### {heading}", "", "| Motivo | Ocorrências |", "| --- | ---: |"]
        lines += [f"| {str(reason).replace('|', '/').replace(chr(10), ' ')} | {count} |" for reason, count in counts_by_reason.items()] or ["| Nenhum registrado | 0 |"]
        lines += [""]
    if report["cost"]["local_api_charges_usd"] == 0:
        lines += ["Cobrança de API na execução Ollama local: **US$ 0**. Hardware e energia não foram monetizados.", ""]
    else:
        lines += ["Custo monetário de API não medido para esta proveniência; hardware não monetizado.", ""]
    lines += ["## Protocolo e reprodução", "",
        "O [protocolo fixado antes da execução](plan.md) usa as sete classes da taxonomia v0, índice exclusivamente de desenvolvimento e todas as consultas da calibração. O [baseline preservado](../dataset/benchmark.md) foi comparado pelas predições já armazenadas, sem retreino ou alteração de dados.", "",
        "A matriz usa referências nas linhas, sete classes e uma coluna adicional de abstenção nas colunas. As métricas por classe usam suporte integral, inclusive quando o motor se abstém. Ausência de exemplos numa classe resulta em F1 zero, sem mudar o denominador da macro F1.", "",
        "Presença literal de citações não demonstra sustentação semântica: `evidence_semantics=not_assessed`. Não há conjunto especializado de fatores/evidências anotados nem julgamentos suficientes para Recall@K ou alegação de qualidade da recuperação. Esta separação aleatória histórica não estima generalização temporal ou uso operacional.", "",
        f"SHA-256 do manifesto: `{report['reproducibility']['manifest_sha256']}`. SHA-256 do baseline: `{report['reproducibility']['baseline_sha256']}`.", "",
        "O artefato JSON registra configurações homogêneas de grafo, prompt, modelo e índice, predições sem narrativas, estados, falhas, cobertura e uso observado. Resultados misturando configurações, identidades incompatíveis ou evidências inválidas são rejeitados antes da pontuação. Instalação e comandos estão no [README do worker](../../apps/ai-worker/README.md).", ""]
    return "\n".join(lines)


def render_metrics(report):
    engine = report["engine"]["metrics"]
    baselines = report["baseline"]
    lines = ["## Classificação na calibração", "", "| Modelo | Macro F1 | Accuracy |", "| --- | ---: | ---: |"]
    for label, metric in (("Classe majoritária", baselines["majority"]), ("TF-IDF + regressão logística", baselines["logistic_regression"]), ("Motor, incluindo abstenções", engine)):
        lines.append(f"| {label} | {metric['macro_f1']:.4f} | {metric['accuracy']:.4f} |" if metric else f"| {label} | Não calculado | Não calculado |")
    if engine is None:
        return lines + [""]
    lines += ["", f"Diferença de macro F1 motor − regressão logística: **{report['comparison']['macro_f1_delta_vs_logistic_regression']:.4f}**. Medida descritiva condicional a esta execução; sem seleção de configuração pelo resultado.", "",
        "| Classe | Precisão motor | Revocação motor | F1 motor | F1 baseline | Suporte |", "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for label in report["classes"]:
        metric = engine["per_class"][label]
        baseline = baselines["logistic_regression"]["per_class"][label]
        lines.append(f"| {label} | {metric['precision']:.4f} | {metric['recall']:.4f} | {metric['f1']:.4f} | {baseline['f1']:.4f} | {metric['support']} |")
    lines += ["", "### Matriz de confusão do motor", "", "| Referência / predição | " + " | ".join(engine["confusion_columns"]) + " |",
        "| --- | " + " | ".join("---:" for _ in engine["confusion_columns"]) + " |"]
    lines += [f"| {label} | " + " | ".join(map(str, row)) + " |" for label, row in zip(report["classes"], engine["confusion_matrix"], strict=True)]
    return lines + [""]
