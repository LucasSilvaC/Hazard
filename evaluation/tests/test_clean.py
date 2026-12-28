import json

from hazard_eval.clean import build_dataset
from test_asrs import build_row, write_dataset

PRIMARY_PROBLEM = "Assessments.1_Primary Problem"
HUMAN_FACTORS = "Person 1.7_Human Factors"
NARRATIVE = "Report 1_Narrative"


def read_rows(directory, result, artifact):
    path = directory / result["files"][artifact]["path"]
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def run_cleaning(directory, rows):
    manifest = write_dataset(directory, rows)
    source = json.loads(manifest.read_text())
    manifest.write_text(json.dumps(source | {"name": "sample", "revision": "fixture"}))
    taxonomy = directory / "taxonomy.pdf"
    taxonomy.write_bytes(b"fixture")
    raw_path = directory / "raw" / "sample.jsonl"
    original = raw_path.read_bytes()
    result = build_dataset(manifest, taxonomy, directory)
    assert raw_path.read_bytes() == original
    return result


def test_normalizes_fields_and_audits_duplicate_and_conflicting_labels(tmp_path):
    canonical = build_row(**{
        NARRATIVE: "  Painel\t solto.\n Nova linha. ",
        "Events_Anomaly": "Conflict Ground Conflict ;  Less   Severe",
        HUMAN_FACTORS: " Training/Qualification; training / qualification; Confusion ",
    })
    duplicate = canonical | {
        "acn_num_ACN": "1000002",
        "Person 1.10_ASRS Report Number.Accession Number": "1000002",
        NARRATIVE: "painel solto. nova linha.",
    }
    conflict = canonical | {"acn_num_ACN": "1000003", NARRATIVE: "Outro relato."}
    disagrees = conflict | {"acn_num_ACN": "1000004", PRIMARY_PROBLEM: "Aircraft"}

    result = run_cleaning(tmp_path, [canonical, duplicate, conflict, disagrees])

    cleaned, = read_rows(tmp_path, result, "clean")
    assert cleaned["accession_number"] == "1000001"
    assert cleaned["event_month"] == "2015-03"
    assert cleaned["narrative"] == "Painel solto. Nova linha."
    assert cleaned["narrative_original"] == canonical[NARRATIVE]
    assert cleaned["source_line"] == 1
    assert cleaned["anomalies"] == ["Conflict Ground Conflict, Less Severe"]
    assert cleaned["human_factors"] == ["Confusion", "Training / Qualification"]
    exclusions = read_rows(tmp_path, result, "exclusions")
    assert [row["reasons"] for row in exclusions] == [
        ["duplicate_narrative"],
        ["conflicting_duplicate_labels"],
        ["conflicting_duplicate_labels"],
    ]
    assert exclusions[0]["retained_accession_number"] == "1000001"
    assert [row["source_line"] for row in exclusions] == [2, 3, 4]


def test_excludes_unreliable_labels_and_keeps_taxonomy_write_ins(tmp_path):
    rows = [
        build_row(**{PRIMARY_PROBLEM: " ", HUMAN_FACTORS: " "}),
        build_row(**{PRIMARY_PROBLEM: " ambiguous ", NARRATIVE: "Relato dois."}),
        build_row(Events_Anomaly="No Specific Anomaly Occurred All Types; ATC Issue All Types"),
        build_row(**{PRIMARY_PROBLEM: "Aircraft; Procedure", NARRATIVE: "Relato quatro."}),
        build_row(Events_Anomaly="Other Laser", **{NARRATIVE: "Relato cinco."}),
        build_row(Events_Anomaly="Ground Event / Encounter Other / Unknown"),
    ]
    rows = [
        dict(row, acn_num_ACN=str(1000001 + index))
        for index, row in enumerate(rows)
    ]
    result = run_cleaning(tmp_path, rows)

    assert [row["anomalies"] for row in read_rows(tmp_path, result, "clean")] == [["Other Laser"]]
    assert result["exclusions_by_reason"] == {
        "missing_primary_problem": 1,
        "ambiguous_primary_problem": 1,
        "conflicting_anomalies": 1,
        "invalid_primary_problem": 1,
        "ambiguous_anomalies": 1,
    }


def test_keeps_missing_auxiliary_labels_and_groups_through_excluded_reports(tmp_path):
    related_acn = "Person 1.10_ASRS Report Number.Accession Number"
    rows = [
        build_row(**{NARRATIVE: "Panel loose.", HUMAN_FACTORS: "", related_acn: "1000002"}),
        build_row(**{NARRATIVE: "Excluded report.", PRIMARY_PROBLEM: "", related_acn: "1000003"}),
        build_row(**{NARRATIVE: "Independent wording.", related_acn: ""}),
        build_row(**{NARRATIVE: "Panel loose!", related_acn: ""}),
    ]
    result = run_cleaning(tmp_path, [
        dict(row, acn_num_ACN=str(1000001 + index)) for index, row in enumerate(rows)
    ])
    kept = read_rows(tmp_path, result, "clean")
    excluded, = read_rows(tmp_path, result, "exclusions")

    assert len(kept) == 3
    assert kept[0]["missing_auxiliary_labels"] == ["missing_human_factors"]
    assert {row["group_id"] for row in [*kept, excluded]} == {"1000001"}
    assert result["kept_groups_with_multiple_reports"] == 1
