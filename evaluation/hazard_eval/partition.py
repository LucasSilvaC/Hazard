import argparse
import hashlib
import json
import os
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from hazard_eval.asrs import DatasetError, verify_checksum

SPLIT_RATIOS = {"development": 0.6, "calibration": 0.2, "test": 0.2}
SEED = 42
SHINGLE_SIZE = 5
JACCARD_THRESHOLD = 0.8


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def is_maintenance(row: dict) -> bool:
    return any("Technician" in label for label in row["reporter_functions"]) or any(
        "Maintenance" in label for label in row["anomalies"]
    )


def read_clean(source: Path) -> tuple[dict, list[dict]]:
    manifest = read_json(source)
    artifact = manifest["files"]["clean"]
    path = source.parent / artifact["path"]
    verify_checksum(path, artifact["sha256"])
    with path.open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream]
    if len(rows) != artifact["records"]:
        raise DatasetError("Contagem do corpus limpo difere do manifesto.")
    return manifest, rows


def validate_taxonomy(taxonomy: dict) -> None:
    classes = taxonomy["classes"]
    if not classes or len(set(classes)) != len(classes):
        raise DatasetError("Classes da taxonomia vazias ou repetidas.")
    if set(taxonomy["mapping"].values()) != set(classes):
        raise DatasetError("Mapeamento da taxonomia incompatível com classes.")


def shingles(narrative: str) -> set[tuple[str, ...]]:
    words = re.findall(r"\w+", narrative.casefold())
    if len(words) < SHINGLE_SIZE:
        return {tuple(words)} if words else set()
    return {tuple(words[index:index + SHINGLE_SIZE]) for index in range(len(words) - SHINGLE_SIZE + 1)}


def group_reports(rows: list[dict]) -> tuple[dict[str, str], list[dict]]:
    parents = {row["group_id"]: row["group_id"] for row in rows}

    def root(group: str) -> str:
        while group != parents[group]:
            parents[group] = parents[parents[group]]
            group = parents[group]
        return group

    def merge(first: str, second: str) -> None:
        left, right = sorted((root(first), root(second)))
        parents[right] = left

    indexed: dict[tuple[str, ...], list[int]] = defaultdict(list)
    token_sets = []
    pairs = []
    for index, row in enumerate(rows):
        tokens = shingles(row["narrative"])
        overlaps = Counter(previous for token in tokens for previous in indexed[token])
        for previous, intersection in sorted(overlaps.items()):
            union = len(tokens) + len(token_sets[previous]) - intersection
            if intersection * 5 < union * 4:
                continue
            other = rows[previous]
            merge(row["group_id"], other["group_id"])
            pairs.append({"left": other["accession_number"], "right": row["accession_number"],
                "intersection": intersection, "union": union, "jaccard": intersection / union})
        for token in tokens:
            indexed[token].append(index)
        token_sets.append(tokens)
    return {row["accession_number"]: root(row["group_id"]) for row in rows}, pairs


def assign_groups(rows: list[dict], groups: dict[str, str]) -> dict[str, str]:
    members = defaultdict(list)
    for row in rows:
        members[groups[row["accession_number"]]].append(row)
    labels = Counter(row["target"] for row in rows)
    ordered = sorted(members)
    random.Random(SEED).shuffle(ordered)
    ordered.sort(key=lambda group: (-len(members[group]),
        min(labels[row["target"]] for row in members[group])))
    counts = {split: Counter() for split in SPLIT_RATIOS}
    totals = Counter()
    assignments = {}
    for group in ordered:
        distribution = Counter(row["target"] for row in members[group])

        def cost(split: str) -> float:
            ratio = SPLIT_RATIOS[split]
            change = sum(((counts[split][label] + count - labels[label] * ratio) ** 2
                - (counts[split][label] - labels[label] * ratio) ** 2) / max(labels[label] * ratio, 1)
                for label, count in distribution.items())
            expected = len(rows) * ratio
            return change + 0.1 * ((totals[split] + len(members[group]) - expected) ** 2
                - (totals[split] - expected) ** 2) / max(expected, 1)

        chosen = min(SPLIT_RATIOS, key=cost)
        assignments[group] = chosen
        counts[chosen].update(distribution)
        totals[chosen] += len(members[group])
    return assignments


def build_partition(source: Path, taxonomy_path: Path, output: Path) -> dict:
    source_manifest, corpus = read_clean(source)
    taxonomy = read_json(taxonomy_path)
    validate_taxonomy(taxonomy)
    rows = sorted((row for row in corpus if is_maintenance(row)), key=lambda row: row["accession_number"])
    if not rows:
        raise DatasetError("Recorte de manutenção vazio.")
    if len({row["accession_number"] for row in rows}) != len(rows):
        raise DatasetError("ACN repetido no corpus de manutenção.")
    for row in rows:
        if row["primary_problem"] not in taxonomy["mapping"]:
            raise DatasetError(f"Alvo fora da taxonomia: {row['primary_problem']}")
        row["target"] = taxonomy["mapping"][row["primary_problem"]]
    groups, pairs = group_reports(rows)
    splits = assign_groups(rows, groups)
    assignments = [{"accession_number": row["accession_number"], "source_group_id": row["group_id"],
        "group_id": groups[row["accession_number"]], "split": splits[groups[row["accession_number"]]],
        "target": row["target"], "original_target": row["primary_problem"]} for row in rows]
    result = {
        "name": "asrs-maintenance-v1", "version": 1,
        "source_manifest": Path(os.path.relpath(source, output.parent)).as_posix(),
        "source_manifest_sha256": digest(source), "source_clean": source_manifest["files"]["clean"],
        "taxonomy": {"path": Path(os.path.relpath(taxonomy_path, output.parent)).as_posix(),
            "sha256": digest(taxonomy_path), "name": taxonomy["name"]},
        "classes": taxonomy["classes"], "input_features": ["narrative"],
        "config": {"seed": SEED, "ratios": SPLIT_RATIOS, "grouping": "clean groups + word shingle Jaccard",
            "shingle_size": SHINGLE_SIZE, "jaccard_threshold": JACCARD_THRESHOLD},
        "selected_records": len(rows), "source_records": len(corpus),
        "selected_groups": len(set(groups.values())), "near_duplicate_pairs": pairs,
        "partitions": {split: {"records": sum(row["split"] == split for row in assignments),
            "groups": len({row["group_id"] for row in assignments if row["split"] == split}),
            "class_counts": dict(Counter(row["target"] for row in assignments if row["split"] == split))}
            for split in SPLIT_RATIOS}, "assignments": assignments,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return result


def load_partition(path: Path) -> tuple[dict, dict[str, list[dict]]]:
    manifest = read_json(path)
    source = path.parent / manifest["source_manifest"]
    verify_checksum(source, manifest["source_manifest_sha256"])
    source_manifest, corpus = read_clean(source)
    if source_manifest["files"]["clean"] != manifest["source_clean"]:
        raise DatasetError("Referência ao corpus limpo incompatível.")
    taxonomy_path = path.parent / manifest["taxonomy"]["path"]
    verify_checksum(taxonomy_path, manifest["taxonomy"]["sha256"])
    taxonomy = read_json(taxonomy_path)
    validate_taxonomy(taxonomy)
    if manifest["classes"] != taxonomy["classes"]:
        raise DatasetError("Classes do manifesto diferem da taxonomia.")
    selected = sorted((row for row in corpus if is_maintenance(row)), key=lambda row: row["accession_number"])
    expected_groups, expected_pairs = group_reports(selected)
    if expected_pairs != manifest["near_duplicate_pairs"]:
        raise DatasetError("Auditoria de duplicatas aproximadas difere do corpus.")
    by_acn = {row["accession_number"]: row for row in selected}
    assignments = manifest["assignments"]
    identities = [row["accession_number"] for row in assignments]
    if len(by_acn) != len(selected) or len(set(identities)) != len(identities) or set(identities) != set(by_acn):
        raise DatasetError("Atribuições devem cobrir cada ACN de manutenção exatamente uma vez.")
    partitions = {split: [] for split in SPLIT_RATIOS}
    original_groups = {}
    final_groups = {}
    for assignment in assignments:
        row = by_acn[assignment["accession_number"]]
        split = assignment["split"]
        if split not in partitions:
            raise DatasetError("Partição desconhecida.")
        if (assignment["original_target"] != row["primary_problem"]
            or assignment["target"] != taxonomy["mapping"].get(row["primary_problem"])
            or assignment["target"] not in manifest["classes"]):
            raise DatasetError("Alvo da atribuição incompatível com relato e taxonomia.")
        if assignment["source_group_id"] != row["group_id"]:
            raise DatasetError("Grupo de origem adulterado.")
        if assignment["group_id"] != expected_groups[row["accession_number"]]:
            raise DatasetError("Grupo final difere do agrupamento reproduzido.")
        previous = original_groups.setdefault(row["group_id"], (assignment["group_id"], split))
        if previous != (assignment["group_id"], split):
            raise DatasetError("Grupo de origem separado entre atribuições.")
        if final_groups.setdefault(assignment["group_id"], split) != split:
            raise DatasetError("Grupo compartilhado entre partições.")
        partitions[split].append(row | {"target": assignment["target"], "split": split,
            "source_group_id": row["group_id"], "group_id": assignment["group_id"]})
    lookup = {row["accession_number"]: row for row in assignments}
    for pair in manifest["near_duplicate_pairs"]:
        if lookup[pair["left"]]["group_id"] != lookup[pair["right"]]["group_id"]:
            raise DatasetError("Duplicatas aproximadas separadas entre grupos.")
    if manifest["selected_records"] != len(selected):
        raise DatasetError("Contagem de manutenção incompatível.")
    if manifest["source_records"] != len(corpus) or manifest["selected_groups"] != len(final_groups):
        raise DatasetError("Contagem de origem ou grupos incompatível.")
    expected_config = {"seed": SEED, "ratios": SPLIT_RATIOS,
        "grouping": "clean groups + word shingle Jaccard", "shingle_size": SHINGLE_SIZE,
        "jaccard_threshold": JACCARD_THRESHOLD}
    if manifest["config"] != expected_config or manifest["input_features"] != ["narrative"]:
        raise DatasetError("Protocolo de particionamento ou features incompatível.")
    canonical_rows = [row | {"target": taxonomy["mapping"][row["primary_problem"]]} for row in selected]
    expected_splits = assign_groups(canonical_rows, expected_groups)
    if any(assignment["split"] != expected_splits[assignment["group_id"]] for assignment in assignments):
        raise DatasetError("Partições diferem da divisão determinística.")
    summaries = {split: {"records": len(rows), "groups": len({row["group_id"] for row in rows}),
        "class_counts": dict(Counter(row["target"] for row in rows))} for split, rows in partitions.items()}
    if manifest["partitions"] != summaries:
        raise DatasetError("Resumos de partições diferem das atribuições.")
    return manifest, partitions


def main() -> int:
    parser = argparse.ArgumentParser(description="Particiona manutenção por grupos e taxonomia v0")
    parser.add_argument("source", type=Path)
    parser.add_argument("taxonomy", type=Path)
    parser.add_argument("output", type=Path)
    arguments = parser.parse_args()
    try:
        result = build_partition(arguments.source, arguments.taxonomy, arguments.output)
    except (DatasetError, OSError, KeyError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{result['name']}: {result['selected_records']} relatos; {result['selected_groups']} grupos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
