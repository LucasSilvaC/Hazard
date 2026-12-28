import hashlib
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

LABEL_SEPARATOR = ";"
MAINTENANCE_FUNCTION = "Technician"
MAINTENANCE_ANOMALY = "Maintenance"
COMMUNICATION_FACTOR = "Communication Breakdown"
EMPTY_NARRATIVE_MARKER = "[report narrative contained no additional information.]"
SPLIT_ANOMALY_PATTERN = re.compile(
    r"(?<![^;])\s*Conflict\s+Ground\s+Conflict\s*;\s*(Critical|Less\s+Severe)\s*(?=;|$)",
    re.IGNORECASE,
)


class DatasetError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Report:
    accession_number: str
    related_accession_numbers: tuple[str, ...]
    source_split: str
    event_month: str
    narrative: str
    second_narrative: str
    synopsis: str
    primary_problem: str
    contributing_factors: tuple[str, ...]
    anomalies: tuple[str, ...]
    reporter_functions: tuple[str, ...]
    human_factors: tuple[str, ...]

    @property
    def has_narrative(self) -> bool:
        return self.narrative.strip().casefold() not in ("", EMPTY_NARRATIVE_MARKER)

    @property
    def is_maintenance(self) -> bool:
        return any(
            MAINTENANCE_FUNCTION in function for function in self.reporter_functions
        ) or any(MAINTENANCE_ANOMALY in anomaly for anomaly in self.anomalies)

    @property
    def is_communication(self) -> bool:
        return COMMUNICATION_FACTOR in self.human_factors


def load_reports(manifest_path: Path) -> list[Report]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    raw_directory = manifest_path.parent / manifest["raw_directory"]
    reports: list[Report] = []
    for source_file in manifest["files"]:
        path = raw_directory / source_file["path"]
        verify_checksum(path, source_file["sha256"])
        file_reports = list(read_reports(path, source_file["source_split"]))
        if len(file_reports) != source_file["records"]:
            raise DatasetError(
                f"{path.name}: esperados {source_file['records']} registros, "
                f"lidos {len(file_reports)}"
            )
        reports.extend(file_reports)
    return reports


def verify_checksum(path: Path, expected: str) -> None:
    if not path.exists():
        raise DatasetError(f"Arquivo ausente: {path}. Veja docs/dataset/README.md")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise DatasetError(f"{path.name}: SHA-256 {actual} difere de {expected}")


def read_reports(path: Path, source_split: str) -> Iterator[Report]:
    with path.open(encoding="utf-8") as lines:
        for line_number, line in enumerate(lines, start=1):
            try:
                yield parse_report(json.loads(line), source_split)
            except (DatasetError, KeyError, TypeError, json.JSONDecodeError) as error:
                raise DatasetError(f"{path.name}:{line_number}: {error!r}") from error


def parse_report(row: dict[str, Any], source_split: str) -> Report:
    accession_number = normalize_accession_number(row["acn_num_ACN"])
    linked_numbers = {
        normalize_accession_number(row[column])
        for column in (
            "Person 1.10_ASRS Report Number.Accession Number",
            "Person 2.10_ASRS Report Number.Accession Number",
        )
    }
    return Report(
        accession_number=accession_number,
        related_accession_numbers=tuple(
            sorted(linked_numbers - {accession_number, ""})
        ),
        source_split=source_split,
        event_month=read_text(row["Time_Date"]),
        narrative=read_narrative(row["Report 1_Narrative"]),
        second_narrative=read_narrative(row["Report 2_Narrative"]),
        synopsis=read_text(row["Report 1.2_Synopsis"]),
        primary_problem=read_text(row["Assessments.1_Primary Problem"]),
        contributing_factors=split_labels(
            row["Assessments_Contributing Factors / Situations"]
        ),
        anomalies=split_labels(restore_anomaly_labels(row["Events_Anomaly"])),
        reporter_functions=split_labels(row["Person 1.3_Function"]),
        human_factors=split_labels(row["Person 1.7_Human Factors"]),
    )


def read_text(raw: Any) -> str:
    return read_narrative(raw).strip()


def read_narrative(raw: Any) -> str:
    if raw is None:
        return ""
    if not isinstance(raw, str):
        raise DatasetError(f"Esperado texto, recebido {type(raw).__name__}")
    return raw


def normalize_accession_number(raw: Any) -> str:
    if type(raw) in (int, float):
        raw = str(raw)
    return read_text(raw).removesuffix(".0")


def restore_anomaly_labels(raw: Any) -> str:
    labels = read_text(raw)
    return SPLIT_ANOMALY_PATTERN.sub(
        lambda match: "Conflict Ground Conflict, "
        + ("Critical" if match[1].casefold() == "critical" else "Less Severe"),
        labels,
    )


def split_labels(raw: Any) -> tuple[str, ...]:
    labels = (label.strip() for label in read_text(raw).split(LABEL_SEPARATOR))
    return tuple(dict.fromkeys(label for label in labels if label))
