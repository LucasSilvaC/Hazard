import json
import hashlib
from dataclasses import asdict

import pytest

from hazard_ops.evaluation import prepare_reviews
from hazard_ops.telemetry import fingerprint
from hazard_ops.single_call import SingleCallEngine
from hazard_worker.contracts import make_input
from hazard_worker.corpus import NarrativeDocument, document_reference, narrative_digest
from hazard_worker.inference import InferenceReply
from scripts.prepare_comparative_reviews import load_inheritance, prepare, prepare_arm


class Client:
    metadata = {"provider": "synthetic_test_double", "model": "fixture-model"}

    def __init__(self, completed):
        self.completed = completed

    def generate(self, request, similar_cases, feedback=None):
        determined = request.report_id in self.completed
        content = {"report_id": request.report_id, "narrative_version": request.narrative_version,
                   "narrative_sha256": request.narrative_sha256,
                   "disposition": "determined" if determined else "ambiguous",
                   "classification": {"label": "Aircraft", "evidence": [{"quote": "Panel was loose."}]},
                   "factors": [], "uncertainty_reasons": [] if determined else ["Competing problems"]}
        return InferenceReply(content, {})


def fixtures():
    requests = [make_input(f"report-{letter}", f"group-{letter}", "v1", "Panel was loose.")
                for letter in ("a", "b", "c")]
    original = SingleCallEngine(Client({"report-a"}))
    old_results = [original.run(request).model_dump(mode="json") for request in requests]
    forms = prepare_reviews(requests, old_results)
    partitions = {"adjustment": forms[:1], "confirmation": forms[1:2]}
    new = SingleCallEngine(Client({"report-b"}))
    results = [new.run(request).model_dump(mode="json") for request in requests]
    return requests, results, partitions


def test_additional_reviews_reject_partial_arm_when_selected_case_is_missing():
    requests, results, partitions = fixtures()
    with pytest.raises(ValueError, match="complete"):
        prepare_arm(requests, results[1:], partitions, [], expected_count=3)


def test_additional_reviews_inherit_original_selection_and_partition_despite_changed_states():
    requests, results, partitions = fixtures()
    prepared = prepare_arm(requests, results, partitions, [], expected_count=3)
    assert [form["reference"]["report_id"] for form in prepared["partitions"]["adjustment"]] == ["report-a"]
    assert [form["reference"]["report_id"] for form in prepared["partitions"]["confirmation"]] == ["report-b"]
    adjustment = prepared["partitions"]["adjustment"][0]
    confirmation = prepared["partitions"]["confirmation"][0]
    assert adjustment["analysis"]["status"] == "review_required"
    assert confirmation["analysis"]["status"] == "completed"
    assert adjustment["rubric_version"] == partitions["adjustment"][0]["rubric_version"]
    assert adjustment["review_id"] != partitions["adjustment"][0]["review_id"]
    assert prepared["inheritance"][adjustment["review_id"]] == {
        "original_review_id": partitions["adjustment"][0]["review_id"],
        "report_id": "report-a", "partition": "adjustment"}


def test_additional_reviews_reject_same_report_selected_in_both_partitions():
    requests, results, partitions = fixtures()
    repeated = SingleCallEngine(Client(set())).run(requests[0]).model_dump(mode="json")
    partitions["confirmation"] = prepare_reviews(requests[:1], [repeated])
    with pytest.raises(ValueError, match="selection"):
        prepare_arm(requests, results, partitions, [], expected_count=3)


def test_additional_reviews_blind_model_and_identity_and_resolve_exact_neighbor_narratives():
    requests, results, partitions = fixtures()
    text = "The hydraulic pump failed after maintenance."
    neighbor = NarrativeDocument("neighbor-private", "neighbor-group", "v1", narrative_digest(text), text)
    results[1]["retrieval"]["cases"] = [document_reference(neighbor) | {"score": 0.5}]
    prepared = prepare_arm(requests, results, partitions, [neighbor], expected_count=3)
    blind = prepared["blinded"]["confirmation"][0]
    assert blind["retrieved_narratives"] == [text]
    assert blind["published"]["classification"]["label"] == "Aircraft"
    assert set(blind["published"]) == {"disposition", "classification", "factors", "uncertainty_reasons"}
    assert blind["ratings"] == dict.fromkeys(blind["dimensions"])
    assert blind["reviewer_id"] is None
    assert blind["justification"] is None
    assert set(blind) == {"review_id", "narrative", "published", "status", "review_reasons",
                          "retrieved_narratives", "dimensions", "rating_scale", "rubric_version",
                          "ratings", "reviewer_id", "justification"}
    assert "fixture-model" not in json.dumps(blind)
    assert "report-b" not in json.dumps(blind)
    assert "neighbor-private" not in json.dumps(blind)
    assert prepared["neighbors"]["report-b"] == [asdict(neighbor)]


@pytest.mark.parametrize("violation", ["own_id", "same_group", "duplicate_narrative", "mismatched_reference",
                                      "unknown_neighbor", "repeated_neighbor"])
def test_additional_reviews_refuse_invalid_or_excluded_neighbor_material(violation):
    requests, results, partitions = fixtures()
    text = "Other maintenance report."
    identifier = "report-b" if violation == "own_id" else "neighbor"
    group = "group-b" if violation == "same_group" else "neighbor-group"
    if violation == "duplicate_narrative":
        text = requests[1].narrative
    neighbor = NarrativeDocument(identifier, group, "v1", narrative_digest(text), text)
    case = document_reference(neighbor) | {"score": 0.5}
    if violation == "mismatched_reference":
        case["narrative_version"] = "changed"
    results[1]["retrieval"]["cases"] = [case, case.copy()] if violation == "repeated_neighbor" else [case]
    development = [] if violation == "unknown_neighbor" else [neighbor]
    with pytest.raises(ValueError, match="neighbor"):
        prepare_arm(requests, results, partitions, development, expected_count=3)


def test_additional_reviews_reject_group_overlap_between_adjustment_and_confirmation():
    requests, _, _ = fixtures()
    requests[1] = requests[1].model_copy(update={"group_id": requests[0].group_id})
    engine = SingleCallEngine(Client(set()))
    results = [engine.run(request).model_dump(mode="json") for request in requests]
    forms = prepare_reviews(requests, results)
    partitions = {"adjustment": forms[:1], "confirmation": forms[1:2]}
    with pytest.raises(ValueError, match="group"):
        prepare_arm(requests, results, partitions, [], expected_count=3)


def inherited_package(directory):
    _, _, partitions = fixtures()
    package = directory / "review-package"
    package.mkdir()
    protocol = directory / "protocol.json"
    protocol.write_text("{}", encoding="utf-8")
    source = directory / "preserved-v3.jsonl"
    originals = [form for selected in partitions.values() for form in selected]
    source.write_text("".join(json.dumps(form["analysis"]) + "\n" for form in originals), encoding="utf-8")
    files = {}
    for partition, forms in partitions.items():
        path = package / f"{partition}-forms-private.json"
        path.write_text(json.dumps(forms), encoding="utf-8")
        files[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {"rubric_version": "hazard-review.v1", "counts": {"adjustment": 1, "confirmation": 1},
                "files": files, "protocol_sha256": hashlib.sha256(protocol.read_bytes()).hexdigest(),
                "source_results_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "analysis_bindings": {form["review_id"]: fingerprint(form["analysis"]) for form in originals}}
    (package / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return package, partitions


def test_additional_reviews_refuse_tampered_original_selection_package(tmp_path):
    package, _ = inherited_package(tmp_path)
    path = package / "adjustment-forms-private.json"
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="hash"):
        load_inheritance(tmp_path, expected_counts={"adjustment": 1, "confirmation": 1})


def test_additional_reviews_load_original_partition_order_and_validate_full_analysis_bindings(tmp_path):
    _, partitions = inherited_package(tmp_path)
    assert load_inheritance(tmp_path, expected_counts={"adjustment": 1, "confirmation": 1}) == partitions


@pytest.mark.parametrize("field", ["protocol_sha256", "source_results_sha256", "analysis_bindings", "counts", "rubric_version"])
def test_additional_reviews_reject_original_manifest_binding_drift(tmp_path, field):
    package, _ = inherited_package(tmp_path)
    path = package / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest[field] = {} if field in {"analysis_bindings", "counts"} else "changed"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="Original"):
        load_inheritance(tmp_path, expected_counts={"adjustment": 1, "confirmation": 1})


def test_additional_reviews_bind_entire_original_analysis_to_preserved_results(tmp_path):
    package, _ = inherited_package(tmp_path)
    path = package / "adjustment-forms-private.json"
    forms = json.loads(path.read_text(encoding="utf-8"))
    forms[0]["analysis"]["attempts"][-1]["reason"] = "Changed after original execution"
    path.write_text(json.dumps(forms), encoding="utf-8")
    manifest_path = package / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest["analysis_bindings"][forms[0]["review_id"]] = fingerprint(forms[0]["analysis"])
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="Original"):
        load_inheritance(tmp_path, expected_counts={"adjustment": 1, "confirmation": 1})


def test_additional_review_preparation_refuses_partial_arms_before_creating_output(tmp_path):
    _, results, _ = fixtures()
    for arm in ("single", "budget"):
        (tmp_path / f"{arm}.jsonl").write_text("".join(json.dumps(result) + "\n" for result in results), encoding="utf-8")
    output = tmp_path / "new-package"
    with pytest.raises(ValueError, match="complete"):
        prepare(tmp_path, output)
    assert not output.exists()


def test_additional_review_preparation_preserves_existing_output(tmp_path):
    output = tmp_path / "existing-package"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("preserve", encoding="utf-8")
    with pytest.raises(ValueError, match="new"):
        prepare(tmp_path, output)
    assert marker.read_text(encoding="utf-8") == "preserve"


def test_additional_reviews_preserve_canonical_group_exclusion():
    requests, results, partitions = fixtures()
    canonical = NarrativeDocument("report-b", "canonical-group", "v1",
                                  requests[1].narrative_sha256, requests[1].narrative)
    text = "Other maintenance report."
    neighbor = NarrativeDocument("neighbor", "canonical-group", "v1", narrative_digest(text), text)
    results[1]["retrieval"]["cases"] = [document_reference(neighbor) | {"score": 0.5}]
    with pytest.raises(ValueError, match="neighbor"):
        prepare_arm(requests, results, partitions, [canonical, neighbor], expected_count=3)
