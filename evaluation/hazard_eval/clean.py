import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory

from hazard_eval.asrs import EMPTY_NARRATIVE_MARKER, DatasetError, Report, load_reports
from hazard_eval.asrs_taxonomy import (
    ANOMALIES,
    ASSESSMENT_LABELS,
    HUMAN_FACTORS,
    NO_SPECIFIC_ANOMALY,
    REPORTER_FUNCTIONS,
)

VOCABULARIES = {
    "primary_problem": ASSESSMENT_LABELS,
    "contributing_factors": ASSESSMENT_LABELS,
    "anomalies": ANOMALIES,
    "reporter_functions": REPORTER_FUNCTIONS,
    "human_factors": HUMAN_FACTORS,
}
OPTIONAL_TEXT = ("second_narrative", "synopsis")
UNCERTAIN_LABELS = {"ambiguous", "other", "unknown", "other / unknown"}
ACN_PATTERN = re.compile(r"[1-9][0-9]*")
MONTH_PATTERN = re.compile(r"[0-9]{4}(?:0[1-9]|1[0-2])")
OPTIONAL_LABEL_GAPS = {f"missing_{field}" for field in VOCABULARIES if field != "primary_problem"}
NARRATIVE_TOKEN = re.compile(r"\w+|[%+−-]")


def collapse_whitespace(text: str) -> str:
    return " ".join(text.split())


def label_key(label: str) -> str:
    return collapse_whitespace(re.sub(r"\s*/\s*", " / ", label)).casefold()


CANONICAL_LABELS = {
    field: {label_key(label): label for label in labels}
    for field, labels in VOCABULARIES.items()
}
ASSESSMENT_ALIASES = {
    "ATC Equip / Nav Facility / Buildings": "ATC Equipment / Nav Facility / Buildings",
    "Environment – Non Weather Related": "Environment - Non Weather Related",
    "Environment – Non-Weather Related": "Environment - Non Weather Related",
}
for field in ("primary_problem", "contributing_factors"):
    CANONICAL_LABELS[field].update(
        (label_key(alias), label) for alias, label in ASSESSMENT_ALIASES.items()
    )
CANONICAL_LABELS["contributing_factors"][label_key("Procedure (inc. Airspace Authorization)")] = (
    "Procedure"
)
CANONICAL_LABELS["human_factors"][label_key("Physiological – Other")] = "Physiological - Other"
CANONICAL_LABELS["anomalies"].update(
    (label_key(label), label) for label in ("Other Fatigue", "Other Laser", "Other Unwanted Situation")
)
CANONICAL_LABELS["reporter_functions"][label_key("Safety Manager")] = "Safety Manager"


def normalize_narrative(narrative: str) -> str:
    text = collapse_whitespace(narrative)
    return "" if text.casefold() == EMPTY_NARRATIVE_MARKER else text


def clean_report(report: Report) -> Report:
    labels = {}
    for field, vocabulary in CANONICAL_LABELS.items():
        original = getattr(report, field)
        values = ((original,) if original else ()) if isinstance(original, str) else original
        normalized = {}
        for label in values:
            key = label_key(label)
            normalized.setdefault(key, vocabulary.get(key, collapse_whitespace(label)))
        labels[field] = (
            next(iter(normalized.values()), "")
            if field == "primary_problem"
            else tuple(sorted(normalized.values()))
        )
    return replace(
        report,
        narrative=normalize_narrative(report.narrative),
        second_narrative=normalize_narrative(report.second_narrative),
        synopsis=collapse_whitespace(report.synopsis),
        **labels,
    )


def label_issues(field: str, labels: tuple[str, ...]) -> set[str]:
    if not labels:
        return {f"missing_{field}"}
    issues = set()
    for label in labels:
        key = label_key(label)
        if key in UNCERTAIN_LABELS or key.endswith(" other / unknown"):
            issues.add(f"ambiguous_{field}")
        elif key in CANONICAL_LABELS[field]:
            continue
        elif field == "reporter_functions" or (field == "anomalies" and key.startswith("other ")):
            continue
        else:
            issues.add(f"invalid_{field}")
    return issues


def report_issues(report: Report) -> set[str]:
    issues = set()
    accession_numbers = (report.accession_number, *report.related_accession_numbers)
    if any(not ACN_PATTERN.fullmatch(number) for number in accession_numbers):
        issues.add("invalid_accession_number")
    if not MONTH_PATTERN.fullmatch(report.event_month):
        issues.add("invalid_event_month")
    if not report.narrative:
        issues.add("missing_narrative")
    for field in VOCABULARIES:
        issues.update(label_issues(field, report_labels(report, field)))
    if any(a.startswith(NO_SPECIFIC_ANOMALY) for a in report.anomalies) and any(
        not a.startswith(NO_SPECIFIC_ANOMALY) for a in report.anomalies
    ):
        issues.add("conflicting_anomalies")
    return issues


def report_labels(report: Report, field: str) -> tuple[str, ...]:
    labels = getattr(report, field)
    if isinstance(labels, str):
        return (labels,) if labels else ()
    return labels


def conflicting_labels(field: str, group: list[int], reports: list[Report], issues: list[set[str]]) -> bool:
    assignments = set()
    for index in group:
        labels = report_labels(reports[index], field)
        if field == "anomalies" and "conflicting_anomalies" in issues[index]:
            continue
        if not label_issues(field, labels):
            assignments.add(frozenset(map(label_key, labels)))
    return len(assignments) > 1


def mark_duplicates(reports: list[Report], issues: list[set[str]]) -> dict[int, str]:
    by_acn: dict[str, list[int]] = defaultdict(list)
    by_narrative: dict[str, list[int]] = defaultdict(list)
    for index, report in enumerate(reports):
        by_acn[report.accession_number].append(index)
        if report.narrative:
            by_narrative[report.narrative.casefold()].append(index)

    for group in by_acn.values():
        identities = {(reports[index].narrative.casefold(), reports[index].event_month) for index in group}
        if len(identities) > 1:
            for index in group:
                issues[index].add("conflicting_accession_number")

    retained_acns = {}
    for group in by_narrative.values():
        if len(group) < 2:
            continue
        if any(conflicting_labels(field, group, reports, issues) for field in VOCABULARIES):
            for index in group:
                issues[index].add("conflicting_duplicate_labels")
            continue
        candidates = [index for index in group if not (issues[index] - OPTIONAL_LABEL_GAPS)]
        if not candidates:
            continue
        chosen = min(
            candidates,
            key=lambda index: (not reports[index].second_narrative, int(reports[index].accession_number)),
        )
        for index in candidates:
            if index != chosen:
                issues[index].add("duplicate_narrative")
                retained_acns[index] = reports[chosen].accession_number
    return retained_acns


def write_jsonl(stream, row: dict) -> None:
    stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def group_related_reports(reports: list[Report]) -> list[str]:
    parents: dict[str, str] = {}
    narrative_acns: dict[tuple[str, ...], str] = {}

    def root(acn: str) -> str:
        while acn != parents.setdefault(acn, acn):
            parents[acn] = parents[parents[acn]]
            acn = parents[acn]
        return acn

    def link(left: str, right: str) -> None:
        first, second = sorted((root(left), root(right)))
        parents[second] = first

    identities = []
    for index, report in enumerate(reports, start=1):
        acn = report.accession_number
        identity = acn if ACN_PATTERN.fullmatch(acn) else f"row-{index}"
        identities.append(identity)
        for related in report.related_accession_numbers:
            if ACN_PATTERN.fullmatch(related):
                link(identity, related)
        if report.narrative:
            narrative = report.narrative.casefold()
            tokens = tuple(NARRATIVE_TOKEN.findall(narrative)) or (narrative,)
            link(identity, narrative_acns.setdefault(tokens, identity))

    return [root(identity) for identity in identities]


def write_clean_artifacts(reports: list[Report], directory: Path, name: str) -> dict:
    normalized = [clean_report(report) for report in reports]
    issues = [report_issues(report) for report in normalized]
    retained_acns = mark_duplicates(normalized, issues)
    group_ids = group_related_reports(normalized)
    input_splits = Counter()
    kept_splits = Counter()
    counts_by_reason = Counter()
    kept_labels = {field: Counter() for field in VOCABULARIES}
    changed_fields = Counter()
    kept_label_gaps = Counter()
    group_sizes = Counter()
    clean_path = directory / f"{name}.jsonl"
    exclusions_path = directory / f"{name}-exclusions.jsonl"
    with (
        clean_path.open("w", encoding="utf-8", newline="\n") as clean,
        exclusions_path.open("w", encoding="utf-8", newline="\n") as exclusions,
    ):
        for index, report in enumerate(normalized):
            split = report.source_split
            input_splits[split] += 1
            gaps = issues[index] & OPTIONAL_LABEL_GAPS
            exclusion_reasons = issues[index] - OPTIONAL_LABEL_GAPS
            if exclusion_reasons:
                counts_by_reason.update(exclusion_reasons)
                write_jsonl(exclusions, {
                    "accession_number": report.accession_number,
                    "source_split": split,
                    "source_line": input_splits[split],
                    "reasons": sorted(exclusion_reasons),
                    "missing_auxiliary_labels": sorted(gaps),
                    "group_id": group_ids[index],
                    "retained_accession_number": retained_acns.get(index),
                })
                continue
            kept_splits[split] += 1
            kept_label_gaps.update(gaps)
            group_sizes[group_ids[index]] += 1
            for field in VOCABULARIES:
                kept_labels[field].update(report_labels(report, field))
            changed_fields.update(
                field for field in (*VOCABULARIES, "narrative", *OPTIONAL_TEXT)
                if getattr(reports[index], field) != getattr(report, field)
            )
            row = asdict(report)
            row["event_month"] = f"{report.event_month[:4]}-{report.event_month[4:]}"
            row["source_line"] = input_splits[split]
            row["narrative_original"] = reports[index].narrative
            row["second_narrative_original"] = reports[index].second_narrative
            row["missing_auxiliary_labels"] = sorted(gaps)
            row["group_id"] = group_ids[index]
            write_jsonl(clean, row)

    kept = kept_splits.total()
    original_problems = Counter(report.primary_problem for report in reports)
    missing_original_problems = original_problems.pop("", 0)
    return {
        "input_records": len(reports),
        "kept_records": kept,
        "excluded_records": len(reports) - kept,
        "source_split_counts": {
            split: {"input": count, "kept": kept_splits[split], "excluded": count - kept_splits[split]}
            for split, count in input_splits.items()
        },
        "exclusions_by_reason": dict(counts_by_reason),
        "missing_auxiliary_labels_on_kept_rows": dict(kept_label_gaps),
        "kept_groups": len(group_sizes),
        "kept_groups_with_multiple_reports": sum(size > 1 for size in group_sizes.values()),
        "changes_after_reader_on_kept_rows": dict(changed_fields),
        "primary_problem_counts_before": dict(original_problems),
        "missing_primary_problem_before": missing_original_problems,
        "label_counts_after": {field: dict(counts) for field, counts in kept_labels.items()},
        "files": {
            "clean": describe_file(clean_path, kept),
            "exclusions": describe_file(exclusions_path, len(reports) - kept),
        },
    }


def describe_file(path: Path, records: int) -> dict:
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"path": f"clean/{path.name}", "sha256": digest, "records": records}


def build_dataset(manifest: Path, taxonomy: Path, output: Path) -> dict:
    source = json.loads(manifest.read_text(encoding="utf-8"))
    if len({item["source_split"] for item in source["files"]}) != len(source["files"]):
        raise DatasetError("O manifesto deve ter um arquivo por partição de origem.")
    reports = load_reports(manifest)
    name = f"{source['name']}-clean-v1"
    if not re.fullmatch(r"[a-z0-9-]+", name):
        raise DatasetError("Nome inválido no manifesto de origem.")
    with taxonomy.open("rb") as stream:
        taxonomy_digest = hashlib.file_digest(stream, "sha256").hexdigest()
    directory = output / "clean"
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as staging:
        staged = Path(staging)
        result = {
            "name": name,
            "source_manifest": manifest.name,
            "source_revision": source["revision"],
            "source_files": source["files"],
            "taxonomy": {"file": taxonomy.name, "edition": "2024-04", "sha256": taxonomy_digest},
            **write_clean_artifacts(reports, staged, name),
        }
        summary = staged / f"{name}.json"
        summary.write_text(
            json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        for file in result["files"].values():
            destination = output / file["path"]
            (staged / destination.name).replace(destination)
        summary.replace(output / summary.name)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera a versão limpa e a auditoria do corpus ASRS")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("taxonomy", type=Path)
    arguments = parser.parse_args()
    try:
        result = build_dataset(arguments.manifest, arguments.taxonomy, arguments.manifest.parent)
    except (DatasetError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{result['name']}: {result['kept_records']} mantidos, {result['excluded_records']} excluídos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
