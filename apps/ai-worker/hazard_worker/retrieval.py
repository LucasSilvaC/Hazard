import hashlib
import io
import json
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
from typing import Protocol

import numpy as np

from hazard_worker.corpus import NarrativeDocument, document_reference


class EmbeddingClient(Protocol):
    metadata: dict

    def embed(self, texts: list[str]) -> np.ndarray: ...


class LocalVectorIndex:
    def __init__(self, documents, embedder, vectors, source_metadata):
        self.documents = tuple(documents)
        self.embedder = embedder
        self.vectors = vectors
        self.source_metadata = deepcopy(source_metadata)
        self.metadata = index_metadata(self.documents, vectors, embedder.metadata, source_metadata)

    @classmethod
    def build(cls, documents, embedder, source_metadata):
        documents = tuple(sorted(documents, key=lambda document: document.report_id))
        if not documents or len({document.report_id for document in documents}) != len(documents):
            raise ValueError("Index requires nonempty documents with unique report IDs.")
        if source_metadata.get("index_split") is not None:
            validate_development(documents, source_metadata)
        vectors = normalize_embeddings(embedder.embed([document.narrative for document in documents]), len(documents))
        return cls(documents, embedder, vectors, source_metadata)

    def search(self, request, k=3):
        if type(k) is not int or k < 1:
            raise ValueError("k must be a positive integer.")
        if (request.report_id in self.source_metadata.get("test_report_ids", [])
                or request.group_id in self.source_metadata.get("test_group_ids", [])):
            raise ValueError("Reserved test reports and groups cannot be queried.")
        if self.embedder.metadata != self.metadata["embedding"]:
            raise ValueError("Embedding configuration changed after index creation.")
        query = normalize_embeddings(self.embedder.embed([request.narrative]), 1)[0]
        if query.shape[0] != self.vectors.shape[1]:
            raise ValueError("Embedding query dimension differs from index.")
        scores = np.clip(self.vectors @ query, -1.0, 1.0)
        excluded_groups = {request.group_id} | {document.group_id for document in self.documents
            if document.report_id == request.report_id}
        candidates = [index for index, document in enumerate(self.documents)
            if document.report_id != request.report_id and document.group_id not in excluded_groups
            and document.narrative_sha256 != request.narrative_sha256]
        ranked = sorted(candidates, key=lambda index: (-scores[index], self.documents[index].report_id))
        return [asdict(self.documents[index]) | {"score": float(scores[index])} for index in ranked[:k]]

    def save(self, directory):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "documents.json").write_bytes(serialize_documents(self.documents))
        (directory / "vectors.npy").write_bytes(serialize_vectors(self.vectors))
        (directory / "index.json").write_bytes(canonical_json({"metadata": self.metadata, "source_metadata": self.source_metadata}))

    @classmethod
    def load(cls, directory, embedder, expected_source_metadata):
        directory = Path(directory)
        manifest = json.loads((directory / "index.json").read_text(encoding="utf-8"))
        if manifest["metadata"]["version"] != "local-vector-index.v1":
            raise ValueError("Unsupported index version.")
        documents_bytes = (directory / "documents.json").read_bytes()
        vectors_bytes = (directory / "vectors.npy").read_bytes()
        verify_artifact_hashes(manifest["metadata"], documents_bytes, vectors_bytes)
        if manifest["source_metadata"] != expected_source_metadata:
            raise ValueError("Source metadata differs from current verified corpus.")
        if sha256(canonical_json(manifest["source_metadata"])) != manifest["metadata"]["source_metadata_sha256"]:
            raise ValueError("Source metadata hash integrity failed.")
        if manifest["metadata"]["embedding"] != embedder.metadata:
            raise ValueError("Embedding configuration differs from persisted index.")
        documents = [NarrativeDocument(**report) for report in json.loads(documents_bytes)]
        vectors = np.load(io.BytesIO(vectors_bytes), allow_pickle=False)
        validate_loaded_index(documents, vectors, manifest, embedder.metadata)
        return cls(documents, embedder, vectors, manifest["source_metadata"])


def validate_development(documents, source_metadata):
    if source_metadata["index_split"] != "development":
        raise ValueError("Benchmark index requires development only.")
    identifiers = [document.report_id for document in documents]
    if len(set(identifiers)) != len(identifiers) or set(identifiers) != set(source_metadata["development_report_ids"]):
        raise ValueError("Index must contain exactly development reports.")
    groups = {document.group_id for document in documents}
    if groups != set(source_metadata["development_group_ids"]):
        raise ValueError("Index groups differ from development.")
    for split in ("calibration", "test"):
        if set(identifiers) & set(source_metadata[f"{split}_report_ids"]) or groups & set(source_metadata[f"{split}_group_ids"]):
            raise ValueError("Reserved records or groups cannot enter development index.")
    expected = source_metadata.get("development_references")
    actual = [document_reference(document) for document in sorted(documents, key=lambda document: document.report_id)]
    if expected is None or actual != sorted(expected, key=lambda reference: reference["report_id"]):
        raise ValueError("Narrative identity differs from verified development source.")


def normalize_embeddings(embeddings, count):
    vectors = np.asarray(embeddings, dtype=np.float64)
    if vectors.ndim != 2 or vectors.shape[0] != count or vectors.shape[1] == 0 or not np.isfinite(vectors).all():
        raise ValueError("Embeddings require one finite nonempty vector per narrative.")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or np.any(norms == 0):
        raise ValueError("Embeddings require finite nonzero norms.")
    return vectors / norms


def canonical_json(payload):
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def serialize_documents(documents):
    return canonical_json([asdict(document) for document in documents])


def serialize_vectors(vectors):
    stream = io.BytesIO()
    np.save(stream, vectors, allow_pickle=False)
    return stream.getvalue()


def sha256(payload):
    return hashlib.sha256(payload).hexdigest()


def index_metadata(documents, vectors, embedding, source_metadata):
    visible = {key: source_metadata[key] for key in ("dataset", "scope", "index_split", "manifest_sha256",
        "source_clean_sha256", "taxonomy_sha256", "counts", "classes") if key in source_metadata}
    metadata = {"version": "local-vector-index.v1", "metric": "cosine", "embedding": deepcopy(embedding),
        "source_metadata": deepcopy(visible), "source_metadata_sha256": sha256(canonical_json(source_metadata)),
        "documents_sha256": sha256(serialize_documents(documents)), "vectors_sha256": sha256(serialize_vectors(vectors)),
        "dimension": int(vectors.shape[1]), "records": len(documents)}
    return metadata | {"index_sha256": sha256(canonical_json(metadata))}


def verify_artifact_hashes(metadata, documents_bytes, vectors_bytes):
    descriptor = {key: field for key, field in metadata.items() if key != "index_sha256"}
    if sha256(canonical_json(descriptor)) != metadata["index_sha256"]:
        raise ValueError("Index metadata hash integrity failed.")
    if sha256(documents_bytes) != metadata["documents_sha256"] or sha256(vectors_bytes) != metadata["vectors_sha256"]:
        raise ValueError("Index document or vector hash integrity failed.")


def validate_loaded_index(documents, vectors, manifest, embedding):
    if not documents or len({document.report_id for document in documents}) != len(documents):
        raise ValueError("Index document integrity failed: empty or duplicate IDs.")
    normalize_embeddings(vectors, len(documents))
    if not np.allclose(np.linalg.norm(vectors, axis=1), 1.0, rtol=1e-12, atol=1e-12):
        raise ValueError("Index vector normalization integrity failed.")
    if manifest["source_metadata"].get("index_split") is not None:
        validate_development(documents, manifest["source_metadata"])
    if index_metadata(documents, vectors, embedding, manifest["source_metadata"]) != manifest["metadata"]:
        raise ValueError("Index metadata integrity differs from documents and vectors.")
