import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path

from hazard_ops.evaluation import prepare_reviews, validated_entries, validated_forms
from hazard_ops.telemetry import fingerprint
from hazard_worker.batch import read_results
from hazard_worker.benchmark import uniform_configuration
from hazard_worker.contracts import AnalysisInput
from hazard_worker.corpus import document_reference, load_benchmark
from scripts.report_experiment import build_reports


ROOT = Path(__file__).resolve().parents[3]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(content, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def neighbor_material(form, development):
    reference = form["reference"]
    excluded_groups = {reference["group_id"]}
    canonical = development.get(reference["report_id"])
    if canonical is not None:
        excluded_groups.add(canonical.group_id)
    material, seen = [], set()
    for neighbor in form["analysis"]["retrieval"]["cases"]:
        identifier = neighbor.get("report_id")
        document = development.get(identifier)
        if document is None or identifier in seen:
            raise ValueError("Unknown or repeated neighbor")
        if any(neighbor.get(key) != value for key, value in document_reference(document).items()):
            raise ValueError("Retrieved neighbor identity differs from development")
        if (identifier == reference["report_id"] or document.group_id in excluded_groups
                or document.narrative_sha256 == reference["narrative_sha256"]):
            raise ValueError("Excluded neighbor in additional review")
        seen.add(identifier)
        material.append(asdict(document))
    return material


def blinded_form(form, neighbors):
    analysis = form["analysis"]
    published = analysis["published"]
    if published is not None:
        published = {key: published[key] for key in ("classification", "factors", "disposition", "uncertainty_reasons")}
    return {"review_id": form["review_id"], "narrative": form["narrative"], "published": published,
            "status": analysis["status"], "review_reasons": analysis["review_reasons"],
            "retrieved_narratives": [neighbor["narrative"] for neighbor in neighbors],
            "dimensions": form["dimensions"], "rating_scale": form["rating_scale"],
            "rubric_version": form["rubric_version"], "ratings": dict.fromkeys(form["dimensions"]),
            "reviewer_id": None, "justification": None}


def prepare_arm(requests, results, partitions, development, expected_count=418):
    requests, indexed = validated_entries(requests, results)
    if len(requests) != expected_count or len(indexed) != expected_count:
        raise ValueError("Additional review requires a complete arm")
    originals = [form for selected in partitions.values() for form in selected]
    validated_forms(originals)
    identifiers = [form["reference"]["report_id"] for form in originals]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("Original selection repeats a report")
    groups = [{form["reference"]["group_id"] for form in selected} for selected in partitions.values()]
    if any(left & right for index, left in enumerate(groups) for right in groups[index + 1:]):
        raise ValueError("Original review partitions share a group")
    uniform_configuration(indexed.values())
    rubric = originals[0]["rubric_version"]
    forms = {form["reference"]["report_id"]: form
             for form in prepare_reviews(requests, results, rubric_version=rubric)}
    prepared, inheritance, blinded, neighbors = {}, {}, {}, {}
    development = {document.report_id: document for document in development}
    for partition, selected in partitions.items():
        prepared[partition] = []
        blinded[partition] = []
        for original in selected:
            identifier = original["reference"]["report_id"]
            if identifier not in forms or forms[identifier]["reference"] != original["reference"]:
                raise ValueError("Selected review identity differs from the new arm")
            form = forms[identifier]
            prepared[partition].append(form)
            neighbors[identifier] = neighbor_material(form, development)
            blinded[partition].append(blinded_form(form, neighbors[identifier]))
            inheritance[form["review_id"]] = {"original_review_id": original["review_id"],
                                             "report_id": identifier, "partition": partition}
    return {"partitions": prepared, "inheritance": inheritance, "blinded": blinded, "neighbors": neighbors}


def load_inheritance(directory, expected_counts=None):
    package = directory / "review-package"
    manifest = read(package / "manifest.json")
    for filename, digest in manifest["files"].items():
        path = (package / filename).resolve()
        if path.parent != package.resolve() or sha256(path) != digest:
            raise ValueError("Original review package hash differs")
    counts = expected_counts or {"adjustment": 18, "confirmation": 36}
    partitions = {}
    for partition in counts:
        filename = f"{partition}-forms-private.json"
        if filename not in manifest["files"]:
            raise ValueError("Original selection forms have no manifest hash")
        partitions[partition] = read(package / filename)
    originals = [form for selected in partitions.values() for form in selected]
    validated_forms(originals)
    bindings = {form["review_id"]: fingerprint(form["analysis"]) for form in originals}
    if (manifest.get("counts") != counts or {name: len(forms) for name, forms in partitions.items()} != counts
            or manifest.get("rubric_version") != "hazard-review.v1"
            or any(form["rubric_version"] != manifest["rubric_version"] for form in originals)
            or manifest.get("protocol_sha256") != sha256(directory / "protocol.json")
            or manifest.get("source_results_sha256") != sha256(directory / "preserved-v3.jsonl")
            or manifest.get("analysis_bindings") != bindings):
        raise ValueError("Original review manifest binding differs")
    archived = {result.input.report_id: result.model_dump(mode="json")
                for result in read_results(directory / "preserved-v3.jsonl")}
    if any(form["analysis"] != archived.get(form["reference"]["report_id"]) for form in originals):
        raise ValueError("Original selected analysis differs from preserved results")
    return partitions


def prepare(directory, output):
    directory, output = Path(directory), Path(output)
    if output.exists():
        raise ValueError("Additional review output must be new")
    arms = {arm: [result.model_dump(mode="json") for result in read_results(directory / f"{arm}.jsonl")]
            for arm in ("single", "budget")}
    if any(len(results) != 418 for results in arms.values()):
        raise ValueError("Both new arms must be complete with 418 results before additional review")
    build_reports(ROOT, directory)
    corpus = load_benchmark(ROOT / "evaluation/datasets/asrs-maintenance-v1.json")
    requests = read(directory / "requests.json")
    expected = [AnalysisInput(**document_reference(document), narrative=document.narrative).model_dump(mode="json")
                for document in corpus.calibration]
    if len(expected) != 418 or requests != expected:
        raise ValueError("Additional reviews require the exact full calibration cohort")
    partitions = load_inheritance(directory)
    completed = {partition: sum(form["analysis"]["status"] == "completed" for form in forms)
                 for partition, forms in partitions.items()}
    if completed != {"adjustment": 6, "confirmation": 12}:
        raise ValueError("Original review sampling strata differ; do not resample")
    prepared = {arm: prepare_arm(requests, results, partitions, corpus.development)
                for arm, results in arms.items()}
    input_paths = {name: directory / name for name in (
        "protocol.json", "requests.json", "single.jsonl", "budget.jsonl", "preserved-v3.jsonl")}
    package = directory / "review-package"
    input_paths["review-package/manifest.json"] = package / "manifest.json"
    for partition in partitions:
        name = f"review-package/{partition}-forms-private.json"
        input_paths[name] = directory / name
    inputs = {name: sha256(path) for name, path in input_paths.items()}
    output.mkdir(parents=True, exist_ok=False)
    blinded_files, bindings, counts = {}, {}, {}
    for arm, material in prepared.items():
        opaque = fingerprint({"source_results_sha256": inputs[f"{arm}.jsonl"]})[:20]
        blinded_files[arm], bindings[arm], counts[arm] = {}, {}, {}
        for partition, forms in material["partitions"].items():
            write(output / arm / f"{partition}-forms-private.json", forms)
            blind_path = Path("human-blinded") / f"{partition}-{opaque}.json"
            write(output / blind_path, material["blinded"][partition])
            write(output / "human-blinded" / f"{partition}-{opaque}-ratings.json", [])
            blinded_files[arm][partition] = str(blind_path).replace("\\", "/")
            bindings[arm].update({form["review_id"]: fingerprint(form["analysis"]) for form in forms})
            counts[arm][partition] = len(forms)
        write(output / arm / "neighbors-private.json", material["neighbors"])
        write(output / arm / "inheritance-private.json", material["inheritance"])
    instructions = ("# Revisão especializada adicional\n\n"
        "Receba somente os arquivos cegos; não consulte notas do juiz antes de anotar. "
        "Avalie a narrativa e a análise pela rubrica hazard-review.v1: 0 indica erro material, "
        "1 sustentação parcial/omissão material, 2 ausência de problema material identificado. "
        "Use not_assessable quando faltar material. Sem publicação, fidelity/support não são avaliáveis; "
        "sem vizinhos, relevance não é avaliável. Justifique e identifique a revisão.\n\n"
        "Retorne registros com review_id, dimension, rating e rater_version em arquivo separado. "
        "Não altere os pacotes congelados. Campos nulos e listas vazias são modelos de preenchimento, "
        "não julgamentos. Fatores e relevâncias de referência pertencem ao mesmo conjunto de relatos "
        "do pacote original; o vínculo entre versões permanece privado.\n")
    with (output / "human-blinded" / "README.md").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(instructions)
    files = {str(path.relative_to(output)).replace("\\", "/"): sha256(path)
             for path in sorted(output.rglob("*")) if path.is_file()}
    manifest = {"schema_version": "phase3-additional-reviews.v1", "rubric_version": "hazard-review.v1",
        "sampling": "Exact original 54 reports and original adjustment/confirmation membership; no new state or accuracy selection",
        "counts": counts, "input_files_sha256": inputs, "files": files, "analysis_bindings": bindings,
        "blinded_files_private_mapping": blinded_files,
        "source_files_sha256": {name: sha256(ROOT / name) for name in (
            "apps/ai-worker/scripts/prepare_comparative_reviews.py", "apps/ai-worker/scripts/report_experiment.py",
            "apps/ai-worker/hazard_ops/evaluation.py")},
        "human_ratings_observed": 0, "accepted_analyses_observed": 0,
        "calibration_status": "not_established", "judge_called": False,
        "annotation_scope": "Reuse original factor and relevance reference tasks through private inheritance; new emitted-factor mapping requires specialist annotation"}
    write(output / "manifest.json", manifest)
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description="Prepara revisão cega adicional dos mesmos 54 relatos")
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        manifest = prepare(args.directory, args.output)
    except (ValueError, TypeError, KeyError, OSError) as error:
        print(f"Additional review failed ({type(error).__name__}); verify complete local arms and a new output path.",
              file=sys.stderr)
        return 1
    print(json.dumps({"prepared": True, "counts": manifest["counts"], "human_ratings_observed": 0}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
