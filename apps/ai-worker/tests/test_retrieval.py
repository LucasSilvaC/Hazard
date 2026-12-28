import hashlib
import json
from dataclasses import asdict

import numpy as np
import pytest

from hazard_worker.corpus import NarrativeDocument, load_benchmark, narrative_digest
from hazard_worker.retrieval import LocalVectorIndex


class SyntheticEmbeddingClient:
    metadata = {"provider": "synthetic-test-double", "model": "fixture", "revision": "v1"}

    def __init__(self):
        self.received = []

    def embed(self, texts):
        self.received.extend(texts)
        return np.array([[1.0, 0.0] for _ in texts])


def document(report_id, group_id=None, narrative=None):
    narrative = narrative if narrative is not None else f"Panel loose in report {report_id}."
    return NarrativeDocument(report_id, group_id or report_id, "fixture-v1", narrative_digest(narrative), narrative)


def test_search_excludes_query_and_its_entire_related_group_before_top_k():
    query = document("query", "related")
    reports = [query, document("duplicate", "related"), document("safe-b"), document("safe-a")]
    index = LocalVectorIndex.build(reports, SyntheticEmbeddingClient(), {"scope": "synthetic"})
    matches = index.search(query, k=2)
    assert [match["report_id"] for match in matches] == ["safe-a", "safe-b"]


def test_benchmark_index_rejects_calibration_or_test_records_before_embedding():
    embedder = SyntheticEmbeddingClient()
    metadata = {"index_split": "development", "development_report_ids": ["development"],
        "development_group_ids": ["development"], "calibration_report_ids": ["calibration"],
        "calibration_group_ids": ["calibration"], "test_report_ids": ["test"], "test_group_ids": ["test"]}
    with pytest.raises(ValueError, match="development"):
        LocalVectorIndex.build([document("development"), document("test")], embedder, metadata)
    assert embedder.received == []


def test_document_rejects_a_narrative_that_does_not_match_its_exact_utf8_hash():
    with pytest.raises(ValueError, match="SHA-256"):
        NarrativeDocument("report", "group", "v1", narrative_digest("Panel secure."), "Panel loose.")


def benchmark_fixture(directory):
    from hazard_eval.partition import build_partition

    rows = [{"accession_number": str(index), "group_id": str(index),
        "narrative": f"Independent maintenance report {index}.", "primary_problem": "Aircraft" if index % 2 else "Procedure",
        "reporter_functions": ["Technician"], "anomalies": [], "synopsis": "FORBIDDEN_REFERENCE",
        "human_factors": ["FORBIDDEN_FACTOR"]} for index in range(20)]
    corpus = directory / "clean.jsonl"
    corpus.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    source = directory / "source.json"
    source.write_text(json.dumps({"name": "fixture", "files": {"clean": {"path": corpus.name,
        "sha256": hashlib.sha256(corpus.read_bytes()).hexdigest(), "records": len(rows)}}}), encoding="utf-8")
    taxonomy = directory / "taxonomy.json"
    taxonomy.write_text(json.dumps({"name": "fixture-v0", "classes": ["Aircraft", "Procedure"],
        "mapping": {"Aircraft": "Aircraft", "Procedure": "Procedure"}}), encoding="utf-8")
    manifest_path = directory / "partition.json"
    manifest = build_partition(source, taxonomy, manifest_path)
    return manifest_path, manifest


def test_benchmark_projects_narratives_and_never_exposes_reserved_text_or_reference_fields(tmp_path):
    path, manifest = benchmark_fixture(tmp_path)
    corpus = load_benchmark(path)
    assert all(isinstance(report, NarrativeDocument) for report in corpus.development + corpus.calibration)
    inference_fields = {"report_id", "group_id", "narrative_version", "narrative_sha256", "narrative"}
    assert all(set(asdict(report)) == inference_fields for report in corpus.development + corpus.calibration)
    serialized = json.dumps([asdict(report) for report in corpus.development + corpus.calibration])
    assert "FORBIDDEN_REFERENCE" not in serialized and "FORBIDDEN_FACTOR" not in serialized
    reserved = {row["accession_number"] for row in manifest["assignments"] if row["split"] == "test"}
    assert reserved.isdisjoint({report.report_id for report in corpus.development + corpus.calibration})
    assert set(corpus.references) == {report.report_id for report in corpus.calibration}
    assert set(corpus.metadata["test_report_ids"]) == reserved
    assert "narrative" not in json.dumps(corpus.metadata["test_report_ids"])


@pytest.mark.parametrize("vectors", [[[0.0, 0.0]], [[float("nan"), 1.0]], [[float("inf"), 1.0]], [1.0, 2.0], [[1.0, 0.0], [0.0, 1.0]]])
def test_index_rejects_invalid_embeddings_instead_of_ranking_corrupted_vectors(vectors):
    class InvalidSyntheticClient(SyntheticEmbeddingClient):
        def embed(self, texts):
            return vectors

    with pytest.raises(ValueError, match="[Ee]mbedding"):
        LocalVectorIndex.build([document("one")], InvalidSyntheticClient(), {"scope": "synthetic"})


def test_search_requires_a_positive_integer_limit():
    index = LocalVectorIndex.build([document("one")], SyntheticEmbeddingClient(), {"scope": "synthetic"})
    with pytest.raises(ValueError, match="k"):
        index.search(document("query"), k=0)


def test_persisted_index_rejects_a_different_embedding_revision(tmp_path):
    index = LocalVectorIndex.build([document("one")], SyntheticEmbeddingClient(), {"scope": "synthetic"})
    index.save(tmp_path)
    changed = SyntheticEmbeddingClient()
    changed.metadata = changed.metadata | {"revision": "v2"}
    with pytest.raises(ValueError, match="[Ee]mbedding"):
        LocalVectorIndex.load(tmp_path, changed, {"scope": "synthetic"})


@pytest.mark.parametrize("artifact", ["documents", "vectors", "metadata"])
def test_persisted_index_rejects_modified_artifacts_before_search(tmp_path, artifact):
    index = LocalVectorIndex.build([document("one")], SyntheticEmbeddingClient(), {"scope": "synthetic"})
    index.save(tmp_path)
    if artifact == "documents":
        path = tmp_path / "documents.json"
        reports = json.loads(path.read_text(encoding="utf-8"))
        reports[0]["narrative"] = "Changed report."
        reports[0]["narrative_sha256"] = hashlib.sha256(b"Changed report.").hexdigest()
        path.write_text(json.dumps(reports), encoding="utf-8")
    elif artifact == "vectors":
        with (tmp_path / "vectors.npy").open("wb") as stream:
            np.save(stream, np.array([[0.0, 1.0]]), allow_pickle=False)
    else:
        path = tmp_path / "index.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["metadata"]["records"] += 1
        path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="[Hh]ash|[Ii]ntegrity"):
        LocalVectorIndex.load(tmp_path, SyntheticEmbeddingClient(), {"scope": "synthetic"})


@pytest.mark.parametrize("mutation", ["expected", "saved"])
def test_persisted_index_requires_the_current_verified_source_metadata(tmp_path, mutation):
    source_metadata = {"scope": "synthetic", "manifest_sha256": "source-v1"}
    index = LocalVectorIndex.build([document("one")], SyntheticEmbeddingClient(), source_metadata)
    index.save(tmp_path)
    expected = source_metadata
    if mutation == "expected":
        expected = source_metadata | {"manifest_sha256": "source-v2"}
    else:
        path = tmp_path / "index.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["source_metadata"]["manifest_sha256"] = "source-v2"
        path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="[Ss]ource"):
        LocalVectorIndex.load(tmp_path, SyntheticEmbeddingClient(), expected)


def test_benchmark_index_binds_each_development_narrative_to_the_verified_source(tmp_path):
    path, _ = benchmark_fixture(tmp_path)
    corpus = load_benchmark(path)
    original = corpus.development[0]
    replacement = document(original.report_id, original.group_id, "Replaced narrative.")
    altered = [replacement, *corpus.development[1:]]
    embedder = SyntheticEmbeddingClient()
    with pytest.raises(ValueError, match="development"):
        LocalVectorIndex.build(altered, embedder, corpus.metadata)
    assert embedder.received == []


def test_persisted_index_rejects_an_unsupported_version_even_with_a_matching_hash(tmp_path):
    index = LocalVectorIndex.build([document("one")], SyntheticEmbeddingClient(), {"scope": "synthetic"})
    index.save(tmp_path)
    path = tmp_path / "index.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["metadata"]["version"] = "future-index.v99"
    descriptor = {key: field for key, field in manifest["metadata"].items() if key != "index_sha256"}
    manifest["metadata"]["index_sha256"] = hashlib.sha256(json.dumps(descriptor,
        ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="[Vv]ersion"):
        LocalVectorIndex.load(tmp_path, SyntheticEmbeddingClient(), {"scope": "synthetic"})


def test_index_round_trip_preserves_cosine_ranking_without_reembedding_documents(tmp_path):
    class RankedSyntheticClient(SyntheticEmbeddingClient):
        def embed(self, texts):
            self.received.extend(texts)
            vectors = {"Query narrative.": [1.0, 0.0], "Near narrative.": [1.0, 1.0], "Far narrative.": [0.0, 1.0]}
            return np.array([vectors[text] for text in texts])

    reports = [document("near", narrative="Near narrative."), document("far", narrative="Far narrative.")]
    client = RankedSyntheticClient()
    index = LocalVectorIndex.build(reports, client, {"scope": "synthetic"})
    index.save(tmp_path / "first")
    second = RankedSyntheticClient()
    restored = LocalVectorIndex.load(tmp_path / "first", second, {"scope": "synthetic"})
    assert second.received == []
    matches = restored.search(document("query", narrative="Query narrative."), k=2)
    assert [match["report_id"] for match in matches] == ["near", "far"]
    assert matches[0]["score"] == pytest.approx(0.7071067811865475)
    assert matches[1]["score"] == 0.0
    assert client.received == ["Far narrative.", "Near narrative."]
    assert second.received == ["Query narrative."]
    assert restored.metadata == index.metadata
    restored.save(tmp_path / "second")
    assert all((tmp_path / "first" / name).read_bytes() == (tmp_path / "second" / name).read_bytes()
        for name in ("index.json", "documents.json", "vectors.npy"))


def test_search_cannot_bypass_related_group_exclusion_by_changing_the_query_group():
    reports = [document("query", "canonical"), document("related", "canonical"), document("safe")]
    index = LocalVectorIndex.build(reports, SyntheticEmbeddingClient(), {"scope": "synthetic"})
    query = document("query", "incorrect-group")
    assert [match["report_id"] for match in index.search(query, k=1)] == ["safe"]


def test_search_rejects_embedding_configuration_drift_before_encoding_the_query():
    client = SyntheticEmbeddingClient()
    index = LocalVectorIndex.build([document("one")], client, {"scope": "synthetic"})
    client.received.clear()
    client.metadata = client.metadata | {"revision": "changed"}
    with pytest.raises(ValueError, match="[Ee]mbedding"):
        index.search(document("query"))
    assert client.received == []


@pytest.mark.parametrize("identity", ["report", "group"])
def test_benchmark_search_rejects_reserved_test_queries_before_embedding(tmp_path, identity):
    path, _ = benchmark_fixture(tmp_path)
    corpus = load_benchmark(path)
    client = SyntheticEmbeddingClient()
    index = LocalVectorIndex.build(corpus.development, client, corpus.metadata)
    client.received.clear()
    report_id = corpus.metadata["test_report_ids"][0] if identity == "report" else "unknown-report"
    group_id = corpus.metadata["test_group_ids"][0] if identity == "group" else "unknown-group"
    with pytest.raises(ValueError, match="[Rr]eserved"):
        index.search(document(report_id, group_id))
    assert client.received == []


def test_search_excludes_exact_narrative_duplicates_even_with_different_ids_and_groups():
    reports = [document("duplicate", "other-group", "Exact same narrative."),
        document("safe", "safe-group", "Different report.")]
    query = document("query", "query-group", "Exact same narrative.")
    index = LocalVectorIndex.build(reports, SyntheticEmbeddingClient(), {"scope": "synthetic"})
    assert [match["report_id"] for match in index.search(query, k=1)] == ["safe"]
