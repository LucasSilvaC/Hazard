import argparse
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from statistics import quantiles

from hazard_eval.asrs import DatasetError, Report, load_reports

MISSING_LABEL = "(sem rótulo)"
MAX_TABLE_ROWS = 20


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera o perfil do corpus ASRS")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    arguments = parser.parse_args()
    try:
        reports = load_reports(arguments.manifest)
    except DatasetError as error:
        print(error, file=sys.stderr)
        return 1
    profile = render_profile(arguments.manifest.stem, reports)
    arguments.output.write_text(profile, encoding="utf-8", newline="\n")
    print(f"{len(reports)} relatos perfilados em {arguments.output}")
    return 0


def render_profile(dataset_name: str, reports: Sequence[Report]) -> str:
    maintenance = [report for report in reports if report.is_maintenance]
    communication = [report for report in reports if report.is_communication]
    sections = [
        f"# Perfil do conjunto `{dataset_name}`",
        "Arquivo gerado por `hazard_eval.profile`. Não edite manualmente. "
        "A interpretação está no [README](README.md).",
        "## Volume e qualidade",
        render_quality(reports),
        "## Relatos por ano",
        render_counts("Ano", (report.event_month[:4] for report in reports), sorted),
        "## Recortes candidatos",
        render_slices(reports, maintenance, communication),
        *render_label_sections("Conjunto completo", reports),
        *render_label_sections("Recorte de manutenção", maintenance),
    ]
    return "\n\n".join(sections) + "\n"


def render_quality(reports: Sequence[Report]) -> str:
    accession_numbers = Counter(report.accession_number for report in reports)
    duplicate_groups = find_duplicate_narratives(reports)
    linked_reports = [
        report
        for report in reports
        if any(number in accession_numbers for number in report.related_accession_numbers)
    ]
    cross_split_groups = [
        group
        for group in duplicate_groups
        if len({report.source_split for report in group}) > 1
    ]
    rows = [
        ("Relatos", len(reports)),
        *sorted(Counter(f"Partição de origem `{r.source_split}`" for r in reports).items()),
        ("Números ACN repetidos", sum(count > 1 for count in accession_numbers.values())),
        ("Relatos que citam o ACN de outro relato do conjunto", len(linked_reports)),
        ("Relatos com segunda narrativa", sum(bool(r.second_narrative) for r in reports)),
        ("Narrativas vazias ou só com marcador", sum(not r.has_narrative for r in reports)),
        ("Relatos sem sinopse", sum(not r.synopsis for r in reports)),
        ("Relatos sem problema principal", sum(not r.primary_problem for r in reports)),
        ("Grupos de narrativas idênticas", len(duplicate_groups)),
        ("Relatos nesses grupos", sum(map(len, duplicate_groups))),
        ("Grupos que cruzam partições de origem", len(cross_split_groups)),
    ]
    return render_table(("Medida", "Valor"), rows)


def find_duplicate_narratives(reports: Iterable[Report]) -> list[list[Report]]:
    groups: dict[str, list[Report]] = defaultdict(list)
    for report in reports:
        if report.has_narrative:
            groups[" ".join(report.narrative.casefold().split())].append(report)
    return [group for group in groups.values() if len(group) > 1]


def render_slices(
    reports: Sequence[Report],
    maintenance: Sequence[Report],
    communication: Sequence[Report],
) -> str:
    in_both = [report for report in maintenance if report.is_communication]
    rows = [
        (name, len(members), *summarize_word_counts(members))
        for name, members in (
            ("Conjunto completo", reports),
            ("Manutenção", maintenance),
            ("Comunicação", communication),
            ("Manutenção e comunicação", in_both),
        )
    ]
    return render_table(
        ("Recorte", "Relatos", "Palavras (P10)", "Mediana", "Palavras (P90)"), rows
    )


def summarize_word_counts(reports: Sequence[Report]) -> tuple[str, str, str]:
    lengths = [len(report.narrative.split()) for report in reports]
    if len(lengths) < 2:
        return "-", "-", "-"
    deciles = quantiles(lengths, n=10, method="inclusive")
    return f"{deciles[0]:.0f}", f"{deciles[4]:.0f}", f"{deciles[8]:.0f}"


def render_label_sections(title: str, reports: Sequence[Report]) -> list[str]:
    return [
        f"## {title}",
        "### Problema principal",
        render_counts(
            "Categoria", (r.primary_problem or MISSING_LABEL for r in reports), rank_counts
        ),
        "### Fatores contribuintes",
        "Um relato pode ter vários fatores.",
        render_multilabel(reports, lambda report: report.contributing_factors),
        "### Anomalias",
        f"Um relato pode ter várias anomalias. A tabela mostra as {MAX_TABLE_ROWS} mais frequentes.",
        render_multilabel(reports, lambda report: report.anomalies),
    ]


def render_multilabel(
    reports: Sequence[Report], read_labels: Callable[[Report], tuple[str, ...]]
) -> str:
    labels = Counter(
        label for report in reports for label in read_labels(report) or (MISSING_LABEL,)
    )
    rows = [
        (label, count, format_share(count, len(reports)))
        for label, count in rank_counts(labels.items())[:MAX_TABLE_ROWS]
    ]
    return render_table(("Rótulo", "Relatos", "% dos relatos"), rows)


def render_counts(
    header: str,
    labels: Iterable[str],
    order: Callable[[Iterable[tuple[str, int]]], list[tuple[str, int]]],
) -> str:
    counts = Counter(labels)
    rows = [
        (label, count, format_share(count, counts.total()))
        for label, count in order(counts.items())
    ]
    return render_table((header, "Relatos", "%"), rows)


def rank_counts(counts: Iterable[tuple[str, int]]) -> list[tuple[str, int]]:
    return sorted(counts, key=lambda entry: (-entry[1], entry[0]))


def format_share(count: int, total: int) -> str:
    return f"{100 * count / total:.1f}".replace(".", ",") if total else "-"


def render_table(headers: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    alignment = ["---", *("---:" for _ in headers[1:])]
    lines = [headers, alignment, *rows]
    return "\n".join(f"| {' | '.join(map(str, line))} |" for line in lines)


if __name__ == "__main__":
    raise SystemExit(main())
