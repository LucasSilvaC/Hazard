import argparse
import importlib.metadata
import json
import os
import platform
import statistics
import subprocess
import sys
import time
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits

from hazard_eval.asrs import DatasetError
from hazard_eval.partition import digest, load_partition


SEED = 42


def train_model(reports):
    model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_df=1.0, sublinear_tf=True)),
        ("classifier", LogisticRegression(C=1, class_weight="balanced", max_iter=1000, random_state=SEED)),
    ])
    return model.fit([row["narrative"] for row in reports], [row["target"] for row in reports])


def evaluate_partitions(partitions, classes, bootstrap_repetitions=1000):
    validate_partitions(partitions, classes)
    if bootstrap_repetitions < 1:
        raise DatasetError("Bootstrap requer ao menos uma repetição.")
    development = partitions["development"]
    calibration = partitions["calibration"]
    targets = [row["target"] for row in calibration]
    started = time.perf_counter()
    model = train_model(development)
    train_seconds = time.perf_counter() - started
    started = time.perf_counter()
    predicted = model.predict([row["narrative"] for row in calibration])
    predict_seconds = time.perf_counter() - started
    majority = DummyClassifier(strategy="most_frequent").fit(
        np.zeros((len(development), 1)), [row["target"] for row in development],
    ).predict(np.zeros((len(calibration), 1)))
    return {
        "test_evaluated": False,
        "classes": classes,
        "sample_counts": {split: len(rows) for split, rows in partitions.items()},
        "calibration": {
            "logistic_regression": score_predictions(targets, predicted, classes),
            "majority": score_predictions(targets, majority, classes),
        },
        "cross_validation": cross_validate(development, classes),
        "paired_group_bootstrap": bootstrap_difference(calibration, predicted, majority, classes, bootstrap_repetitions),
        "timing": {"train_seconds": train_seconds, "calibration_predict_seconds": predict_seconds, "calibration_predict_ms_per_report": predict_seconds * 1000 / len(calibration)},
        "features": {"input_fields": ["narrative"], "vocabulary_size": len(model["tfidf"].vocabulary_)},
        "calibration_year_slices": year_slices(calibration, predicted, majority),
        "predictions": [
            {"accession_number": row["accession_number"], "group_id": row["group_id"], "target": row["target"], "predicted": str(prediction), "majority": str(dummy)}
            for row, prediction, dummy in zip(calibration, predicted, majority, strict=True)
        ],
    }


def validate_partitions(partitions, classes):
    if len(classes) < 2 or len(set(classes)) != len(classes):
        raise DatasetError("Taxonomia requer ao menos duas classes distintas.")
    groups = {}
    accessions = set()
    for split in ("development", "calibration", "test"):
        if not partitions.get(split):
            raise DatasetError(f"Partição vazia: {split}")
        for row in partitions[split]:
            group = row["group_id"]
            if groups.setdefault(group, split) != split:
                raise DatasetError("Um grupo cruza partições.")
            accession = row["accession_number"]
            if accession in accessions:
                raise DatasetError("ACN repetido entre partições.")
            accessions.add(accession)
            if row["target"] not in classes:
                raise DatasetError("Alvo fora da taxonomia.")
            if split != "test" and not row["narrative"].strip():
                raise DatasetError("Narrativa vazia na avaliação.")
    for target in classes:
        development_groups = {row["group_id"] for row in partitions["development"] if row["target"] == target}
        if len(development_groups) < 3:
            raise DatasetError(f"CV de três folds requer três grupos por classe: {target}")


def score_predictions(targets, predicted, classes):
    return {
        "macro_f1": f1_score(targets, predicted, labels=classes, average="macro", zero_division=0),
        "accuracy": accuracy_score(targets, predicted),
        "per_class": classification_report(targets, predicted, labels=classes, output_dict=True, zero_division=0),
        "confusion_matrix": confusion_matrix(targets, predicted, labels=classes).tolist(),
    }


def cross_validate(reports, classes):
    targets = [row["target"] for row in reports]
    groups = [row["group_id"] for row in reports]
    splitter = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=SEED)
    folds = []
    for training, validation in splitter.split(np.zeros(len(reports)), targets, groups):
        training_rows = [reports[index] for index in training]
        validation_rows = [reports[index] for index in validation]
        model = train_model(training_rows)
        predicted = model.predict([row["narrative"] for row in validation_rows])
        expected = [row["target"] for row in validation_rows]
        dummy = DummyClassifier(strategy="most_frequent").fit(np.zeros((len(training), 1)), [targets[index] for index in training]).predict(np.zeros((len(validation), 1)))
        folds.append({
            "training_records": len(training), "validation_records": len(validation),
            "shared_groups": len({groups[index] for index in training} & {groups[index] for index in validation}),
            "logistic_regression_macro_f1": f1_score(expected, predicted, labels=classes, average="macro", zero_division=0),
            "majority_macro_f1": f1_score(expected, dummy, labels=classes, average="macro", zero_division=0),
        })
    return {
        "method": "StratifiedGroupKFold", "n_splits": 3, "seed": SEED, "folds": folds,
        "summary": {name: {"mean": statistics.mean(fold[name] for fold in folds), "sample_std": statistics.stdev(fold[name] for fold in folds)} for name in ("logistic_regression_macro_f1", "majority_macro_f1")},
    }


def bootstrap_difference(reports, predicted, majority, classes, repetitions):
    grouped = defaultdict(list)
    for index, row in enumerate(reports):
        grouped[row["group_id"]].append(index)
    identifiers = sorted(grouped)
    targets = np.array([row["target"] for row in reports])
    random = np.random.default_rng(SEED)
    differences = []
    for _ in range(repetitions):
        indices = [index for group in random.choice(identifiers, len(identifiers), replace=True) for index in grouped[group]]
        differences.append(
            f1_score(targets[indices], predicted[indices], labels=classes, average="macro", zero_division=0)
            - f1_score(targets[indices], majority[indices], labels=classes, average="macro", zero_division=0)
        )
    return {"repetitions": repetitions, "seed": SEED, "groups": len(identifiers), "macro_f1_difference": f1_score(targets, predicted, labels=classes, average="macro", zero_division=0) - f1_score(targets, majority, labels=classes, average="macro", zero_division=0), "percentile_interval_95": np.quantile(differences, [0.025, 0.975]).tolist()}


def year_slices(reports, predicted, majority):
    grouped = defaultdict(list)
    for index, row in enumerate(reports):
        grouped[row["event_month"][:4]].append(index)
    return {
        year: {"records": len(indices), "logistic_regression_accuracy": accuracy_score([reports[index]["target"] for index in indices], predicted[indices]), "majority_accuracy": accuracy_score([reports[index]["target"] for index in indices], majority[indices])}
        for year, indices in sorted(grouped.items())
    }


def metadata(manifest_path):
    package = Path(__file__).resolve().parent
    root = package.parent.parent
    sources = [*sorted(package.glob("*.py")), package.parent / "pyproject.toml", package.parent / "requirements.txt", root / "docs/phase-1/plan.md"]
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=False)
    status = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True, check=False)
    return {
        "manifest_sha256": digest(manifest_path),
        "source_sha256": {path.relative_to(root).as_posix(): digest(path) for path in sources},
        "git_revision": revision.stdout.strip() if revision.returncode == 0 else None,
        "git_dirty": bool(status.stdout.strip()) if status.returncode == 0 else None,
        "python": platform.python_version(), "platform": platform.platform(), "machine": platform.machine(), "logical_cpus": os.cpu_count(),
        "packages": {name: importlib.metadata.version(name) for name in ("scikit-learn", "numpy", "scipy", "joblib", "threadpoolctl", "narwhals")},
        "config": {"seed": SEED, "tfidf": {"ngram_range": [1, 2], "min_df": 2, "max_df": 1.0, "sublinear_tf": True}, "logistic_regression": {"C": 1, "class_weight": "balanced", "max_iter": 1000, "random_state": SEED, "solver": "lbfgs", "tol": 0.0001}, "thread_limit": 1, "bootstrap_repetitions": 1000},
    }


def run_benchmark(manifest_path):
    manifest, partitions = load_partition(manifest_path)
    with threadpool_limits(limits=1), warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        report = evaluate_partitions(partitions, manifest["classes"])
    report["reproducibility"] = metadata(manifest_path)
    report["dataset"] = {"name": manifest["name"], "source_clean": manifest["source_clean"], "taxonomy": manifest["taxonomy"], "partitions": manifest["partitions"]}
    return report


def render_report(report):
    model = report["calibration"]["logistic_regression"]
    dummy = report["calibration"]["majority"]
    cv = report["cross_validation"]["summary"]
    interval = report["paired_group_bootstrap"]
    reproduction = report["reproducibility"]
    counts = report["sample_counts"]
    lines = [
        "# Baseline de classificação — manutenção ASRS v1", "",
        "Relatório gerado por `hazard_eval.baseline`. Mede concordância com `Primary Problem` do ASRS a partir da narrativa; não mede causa raiz nem segurança operacional.", "",
        f"Desenvolvimento: **{counts['development']}** relatos; calibração: **{counts['calibration']}**; teste final reservado: **{counts['test']}**. Nenhuma predição ou métrica foi calculada no teste final.", "",
        "## Resultados", "",
        "| Modelo | Macro F1 em calibração | Accuracy em calibração | Macro F1 CV desenvolvimento (média ± desvio amostral) |", "| --- | ---: | ---: | ---: |",
        f"| Classe majoritária | {dummy['macro_f1']:.4f} | {dummy['accuracy']:.4f} | {cv['majority_macro_f1']['mean']:.4f} ± {cv['majority_macro_f1']['sample_std']:.4f} |",
        f"| TF-IDF + regressão logística | {model['macro_f1']:.4f} | {model['accuracy']:.4f} | {cv['logistic_regression_macro_f1']['mean']:.4f} ± {cv['logistic_regression_macro_f1']['sample_std']:.4f} |", "",
        f"Diferença de macro F1 em calibração: **{interval['macro_f1_difference']:.4f}**; intervalo percentil bootstrap pareado por grupo de 95%: **[{interval['percentile_interval_95'][0]:.4f}, {interval['percentile_interval_95'][1]:.4f}]**, {interval['repetitions']} reamostragens, semente {SEED}, {interval['groups']} grupos. O intervalo é condicional a este corpus e a este modelo; não cobre incerteza de anotação, viés de limpeza ou mudança temporal.", "",
        "Validação cruzada agrupada e aproximadamente estratificada de três folds apenas no desenvolvimento, com TF-IDF reajustado em cada treino. Os folds são correlacionados; o desvio é descritivo, não um intervalo de confiança.", "",
        "## Classes na calibração", "",
        "| Classe | Precisão | Revocação | F1 | Suporte |", "| --- | ---: | ---: | ---: | ---: |",
    ]
    for label in report["classes"]:
        scores = model["per_class"][label]
        lines.append(f"| {label} | {scores['precision']:.4f} | {scores['recall']:.4f} | {scores['f1-score']:.4f} | {int(scores['support'])} |")
    lines += ["", "## Matriz de confusão", "", "Linhas: rótulo de referência; colunas: predição, na ordem abaixo.", "", "| Referência / predição | " + " | ".join(report["classes"]) + " |", "| --- | " + " | ".join("---:" for _ in report["classes"]) + " |"]
    for label, row in zip(report["classes"], model["confusion_matrix"], strict=True):
        lines.append(f"| {label} | " + " | ".join(map(str, row)) + " |")
    confusions = sorted(
        ((count, report["classes"][reference], report["classes"][prediction])
            for reference, row in enumerate(model["confusion_matrix"])
            for prediction, count in enumerate(row) if reference != prediction and count), reverse=True,
    )
    lines += ["", "Os três maiores fluxos de erro são: " + "; ".join(f"{reference} → {prediction} ({count} relatos)" for count, reference, prediction in confusions[:3]) + ". Esses fluxos descrevem discordâncias com os rótulos históricos; não identificam qual interpretação está correta sem revisão humana."]
    for label in ("Parts and Tools", "Other Operations"):
        if label in report["classes"]:
            index = report["classes"].index(label)
            correct = model["confusion_matrix"][index][index]
            support = int(model["per_class"][label]["support"])
            lines += ["", f"{label}: {correct} acertos em {support} referências de calibração. O suporte pequeno limita a interpretação; manter essa falha visível ao comparar o próximo motor."]
    lines += ["", "## Recorte temporal da calibração", "", "| Ano | Relatos | Accuracy logística | Accuracy majoritária |", "| --- | ---: | ---: | ---: |"]
    for year, scores in report["calibration_year_slices"].items():
        lines.append(f"| {year} | {scores['records']} | {scores['logistic_regression_accuracy']:.4f} | {scores['majority_accuracy']:.4f} |")
    lines += [
        "", "## Protocolo, limites e decisão", "",
        "O [protocolo fixado antes do treino](../phase-1/plan.md) usa somente `narrative`, sete classes e configuração fixa, sem busca de hiperparâmetros. A partição chamada calibração é usada aqui como validação; não houve calibração probabilística e os pesos balanceados não justificam interpretar probabilidades como risco.", "",
        "O baseline fornece uma referência reproduzível para a fase 2. Não existe limiar de release operacional aprovado. O resultado histórico com separação por grupos não demonstra generalização para relatos futuros. Other Operations agrega classes distintas e tem pouco suporte; a limpeza exclui casos ambíguos e impõe uma população mais fácil que a fila operacional. Métricas de casos ambíguos e encaminhamento humano exigem amostra própria. Agrupamento por Jaccard limita duplicação textual sem provar ausência de paráfrases. Taxonomia e recorte foram definidos com distribuições do corpus completo antes das partições; o teste reservado não é uma validação externa independente dessas decisões.", "",
        f"Treino local: {report['timing']['train_seconds']:.3f} s; predição dos {counts['calibration']} relatos de calibração: {report['timing']['calibration_predict_seconds']:.3f} s ({report['timing']['calibration_predict_ms_per_report']:.4f} ms/relato, média de lote, sem I/O). Vocabulário: {report['features']['vocabulary_size']} features. Uma execução com limite de uma thread; os tempos não são percentis nem SLA. Não houve chamadas pagas a modelos; custo da infraestrutura local não foi monetizado.", "",
        "## Reprodução", "",
        f"Ambiente usado: Python {reproduction['python']}; scikit-learn {reproduction['packages']['scikit-learn']}; {reproduction['platform']}; {reproduction['logical_cpus']} CPUs lógicas disponíveis, limite de uma thread no cálculo.", "",
        "Na pasta `evaluation/`, com o corpus limpo reproduzido e as partições geradas:", "",
        "```powershell", "python -m pip install -r requirements.txt", "python -m hazard_eval.baseline datasets/asrs-maintenance-v1.json experiments/asrs-maintenance-baseline-v1.json ../docs/dataset/benchmark.md", "python -m pytest -q", "```", "",
        "O [artefato JSON](../../evaluation/experiments/asrs-maintenance-baseline-v1.json) contém métricas sem arredondamento, predições da calibração por ACN, folds, intervalo bootstrap, versões e hashes de código/dados/configuração. Não contém narrativas. Predições e métricas são determinísticas no ambiente fixado; tempos variam por execução. O arquivo de dependências fixa o ambiente Python observado, mas não é um lock multiplataforma com hashes de wheels.", "",
        f"Revisão Git registrada: `{reproduction['git_revision']}`; árvore com alterações locais: `{reproduction['git_dirty']}`. Os hashes de fontes no JSON identificam o código efetivamente executado, incluindo arquivos ainda não commitados.", "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Executa baseline sem consumir o teste final")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("report", type=Path)
    arguments = parser.parse_args()
    try:
        result = run_benchmark(arguments.manifest)
        arguments.output.parent.mkdir(parents=True, exist_ok=True)
        arguments.report.parent.mkdir(parents=True, exist_ok=True)
        arguments.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        arguments.report.write_text(render_report(result), encoding="utf-8", newline="\n")
    except (DatasetError, OSError, KeyError, ValueError, ConvergenceWarning) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Macro F1 em calibração: {result['calibration']['logistic_regression']['macro_f1']:.4f}; teste final reservado")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
