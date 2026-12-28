import hashlib
import json

import pytest

from hazard_eval.asrs import DatasetError, load_reports, parse_report
from hazard_eval.profile import find_duplicate_narratives, render_profile


def build_row(**overrides):
    row = {
        "acn_num_ACN": "1000001",
        "Time_Date": "201503",
        "Person 1.3_Function": "Technician",
        "Person 1.7_Human Factors": "Confusion; Communication Breakdown",
        "Person 1.10_ASRS Report Number.Accession Number": "1000001",
        "Person 2.10_ASRS Report Number.Accession Number": "",
        "Events_Anomaly": "Aircraft Equipment Problem Critical",
        "Assessments_Contributing Factors / Situations": "Manuals; Procedure",
        "Assessments.1_Primary Problem": "Procedure",
        "Report 1_Narrative": "Relato sintético sobre um painel.",
        "Report 2_Narrative": "",
        "Report 1.2_Synopsis": "Sinopse sintética.",
    }
    return row | overrides


def write_dataset(directory, rows, records=None):
    content = "".join(json.dumps(row) + "\n" for row in rows).encode()
    (directory / "raw").mkdir()
    (directory / "raw" / "sample.jsonl").write_bytes(content)
    manifest = directory / "manifest.json"
    source_file = {
        "path": "sample.jsonl",
        "source_split": "train",
        "sha256": hashlib.sha256(content).hexdigest(),
        "records": len(rows) if records is None else records,
    }
    manifest.write_text(json.dumps({"raw_directory": "raw", "files": [source_file]}))
    return manifest


def test_splits_multilabel_fields_without_repetition():
    report = parse_report(
        build_row(**{"Assessments_Contributing Factors / Situations": "MEL; Manuals;MEL; "}),
        "train",
    )
    assert report.contributing_factors == ("MEL", "Manuals")


def test_restores_official_ground_conflict_labels():
    anomalies = "Conflict Ground Conflict; Critical; Conflict Ground Conflict; Less Severe; ATC Issue All Types"
    report = parse_report(build_row(Events_Anomaly=anomalies), "train")
    assert report.anomalies == (
        "Conflict Ground Conflict, Critical",
        "Conflict Ground Conflict, Less Severe",
        "ATC Issue All Types",
    )


def test_normalizes_related_accession_numbers():
    column = "Person 2.10_ASRS Report Number.Accession Number"
    report = parse_report(build_row(**{column: "1000002.0"}), "train")
    assert report.related_accession_numbers == ("1000002",)


@pytest.mark.parametrize(
    ("function", "anomaly", "expected"),
    [
        ("Lead Technician", "ATC Issue All Types", True),
        ("Captain", "Deviation / Discrepancy - Procedural Maintenance", True),
        ("Captain", "ATC Issue All Types", False),
    ],
)
def test_selects_maintenance_by_function_or_anomaly(function, anomaly, expected):
    row = build_row(**{"Person 1.3_Function": function, "Events_Anomaly": anomaly})
    assert parse_report(row, "train").is_maintenance is expected


@pytest.mark.parametrize(
    "narrative", ["", None, "[Report narrative contained no additional information.]"]
)
def test_identifies_missing_narrative(narrative):
    row = build_row(**{"Report 1_Narrative": narrative})
    assert not parse_report(row, "train").has_narrative


def test_groups_duplicate_narratives_ignoring_case_and_spacing():
    reports = [
        parse_report(build_row(**{"Report 1_Narrative": text}), "train")
        for text in ("Painel  solto", "painel solto", "outro caso", "", "")
    ]
    assert [len(group) for group in find_duplicate_narratives(reports)] == [2]


def test_loads_verified_dataset(tmp_path):
    reports = load_reports(write_dataset(tmp_path, [build_row()]))
    assert [report.accession_number for report in reports] == ["1000001"]


def test_rejects_modified_file(tmp_path):
    manifest = write_dataset(tmp_path, [build_row()])
    with (tmp_path / "raw" / "sample.jsonl").open("a") as stream:
        stream.write("{}\n")
    with pytest.raises(DatasetError, match="SHA-256"):
        load_reports(manifest)


def test_rejects_unexpected_record_count(tmp_path):
    with pytest.raises(DatasetError, match="esperados 2"):
        load_reports(write_dataset(tmp_path, [build_row()], records=2))


def test_reports_line_with_missing_column(tmp_path):
    row = build_row()
    del row["Report 1_Narrative"]
    with pytest.raises(DatasetError, match="sample.jsonl:1"):
        load_reports(write_dataset(tmp_path, [row]))


def test_profile_counts_labels_per_report():
    reports = [
        parse_report(build_row(), "train"),
        parse_report(build_row(acn_num_ACN="1000002"), "test"),
    ]
    profile = render_profile("sample", reports)
    assert "| Procedure | 2 | 100,0 |" in profile
    assert "| Grupos que cruzam partições de origem | 1 |" in profile
