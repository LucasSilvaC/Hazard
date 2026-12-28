import hashlib
import json

import pytest

from hazard_eval.asrs import DatasetError
from hazard_eval.partition import build_partition, load_partition


def write_fixture(directory, rows):
    corpus = directory / "clean.jsonl"
    corpus.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    source = directory / "source.json"
    source.write_text(json.dumps({"name": "fixture", "files": {"clean": {
        "path": corpus.name, "sha256": hashlib.sha256(corpus.read_bytes()).hexdigest(),
        "records": len(rows),
    }}}), encoding="utf-8")
    taxonomy = directory / "taxonomy.json"
    taxonomy.write_text(json.dumps({"name": "fixture-v0", "classes": ["Aircraft", "Procedure"],
        "mapping": {"Aircraft": "Aircraft", "Procedure": "Procedure"}}), encoding="utf-8")
    return source, taxonomy, directory / "partition.json"


def report(acn, narrative, group=None, target="Aircraft"):
    return {"accession_number": str(acn), "group_id": str(group or acn),
        "narrative": narrative, "primary_problem": target,
        "reporter_functions": ["Technician"], "anomalies": []}


def test_related_and_near_duplicate_reports_stay_together_reproducibly(tmp_path):
    narrative = " ".join(f"token{index}" for index in range(30))
    rows = [report(1, narrative), report(2, narrative + " extra"),
        report(3, "Unrelated wording.", group=1),
        *[report(10 + index, f"Independent {index}.", target="Procedure") for index in range(20)]]
    source, taxonomy, output = write_fixture(tmp_path, rows)
    result = build_partition(source, taxonomy, output)
    assignments = {row["accession_number"]: row for row in result["assignments"]}
    assert len({assignments[str(acn)]["split"] for acn in (1, 2, 3)}) == 1
    assert len({assignments[str(acn)]["group_id"] for acn in (1, 2, 3)}) == 1
    assert result["near_duplicate_pairs"][0]["left"] == "1"
    first = output.read_bytes()
    build_partition(source, taxonomy, output)
    assert output.read_bytes() == first
    manifest, partitions = load_partition(output)
    assert manifest["classes"] == ["Aircraft", "Procedure"]
    assert sum(map(len, partitions.values())) == 23


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "wrong_target", "wrong_split", "wrong_group", "missing_pair", "wrong_count"])
def test_rejects_partition_edits_that_break_coverage_labels_or_grouping(tmp_path, mutation):
    narrative = " ".join(f"token{index}" for index in range(30))
    rows = [report(1, narrative), report(2, narrative + " extra"),
        *[report(10 + index, f"Independent {index}.", target="Procedure") for index in range(20)]]
    source, taxonomy, output = write_fixture(tmp_path, rows)
    manifest = build_partition(source, taxonomy, output)
    if mutation == "missing":
        manifest["assignments"].pop()
    elif mutation == "duplicate":
        manifest["assignments"].append(manifest["assignments"][0])
    elif mutation == "wrong_target":
        manifest["assignments"][0]["target"] = "Procedure"
    elif mutation == "wrong_split":
        manifest["assignments"][0]["split"] = "unknown"
    elif mutation == "wrong_group":
        manifest["assignments"][0]["group_id"] = "fake"
    elif mutation == "missing_pair":
        manifest["near_duplicate_pairs"] = []
        for assignment in manifest["assignments"]:
            assignment["group_id"] = assignment["source_group_id"]
    else:
        manifest["partitions"]["development"]["records"] = 999
    output.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(DatasetError):
        load_partition(output)


def test_rejects_modified_clean_corpus_before_loading_rows(tmp_path):
    source, taxonomy, output = write_fixture(tmp_path, [report(1, "Panel loose.")])
    build_partition(source, taxonomy, output)
    with (tmp_path / "clean.jsonl").open("a", encoding="utf-8") as stream:
        stream.write("{}\n")
    with pytest.raises(DatasetError, match="SHA-256"):
        load_partition(output)


def test_rejects_unmapped_primary_problem_instead_of_silently_dropping_it(tmp_path):
    source, taxonomy, output = write_fixture(tmp_path, [report(1, "Panel loose.", target="Unknown")])
    with pytest.raises(DatasetError, match="Alvo fora da taxonomia"):
        build_partition(source, taxonomy, output)


def test_short_narratives_group_only_when_the_complete_token_sequence_matches(tmp_path):
    rows = [report(1, "Panel loose."), report(2, "PANEL loose!"), report(3, "Panel secure.")]
    source, taxonomy, output = write_fixture(tmp_path, rows)
    result = build_partition(source, taxonomy, output)
    assignments = {row["accession_number"]: row for row in result["assignments"]}
    assert assignments["1"]["group_id"] == assignments["2"]["group_id"]
    assert assignments["1"]["group_id"] != assignments["3"]["group_id"]
