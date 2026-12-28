import hashlib
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class NarrativeDocument:
    report_id: str
    group_id: str
    narrative_version: str
    narrative_sha256: str
    narrative: str

    def __post_init__(self):
        if any(not isinstance(field, str) or not field.strip() for field in (
            self.report_id, self.group_id, self.narrative_version, self.narrative_sha256, self.narrative,
        )):
            raise ValueError("Narrative identity and text must be nonempty strings.")
        if self.narrative_sha256 != narrative_digest(self.narrative):
            raise ValueError("Narrative SHA-256 differs from exact UTF-8 text.")


def narrative_digest(narrative: str) -> str:
    return hashlib.sha256(narrative.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class BenchmarkCorpus:
    development: list[NarrativeDocument]
    calibration: list[NarrativeDocument]
    references: dict
    metadata: dict
    classes: list[str]


def load_benchmark(manifest_path: Path) -> BenchmarkCorpus:
    from hazard_eval.partition import load_partition

    manifest_path = Path(manifest_path)
    manifest, partitions = load_partition(manifest_path)
    version = f"{manifest['name']}:clean-sha256:{manifest['source_clean']['sha256']}"
    development = project_narratives(partitions["development"], version)
    calibration = project_narratives(partitions["calibration"], version)
    references = {row["accession_number"]: {"target": row["target"], "group_id": row["group_id"]}
        for row in partitions["calibration"]}
    metadata = {"dataset": manifest["name"], "index_split": "development",
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "source_clean_sha256": manifest["source_clean"]["sha256"],
        "taxonomy_sha256": manifest["taxonomy"]["sha256"], "classes": manifest["classes"],
        "counts": {split: len(rows) for split, rows in partitions.items()},
        "development_references": [document_reference(report) for report in development]}
    for split, rows in partitions.items():
        metadata[f"{split}_report_ids"] = sorted(row["accession_number"] for row in rows)
        metadata[f"{split}_group_ids"] = sorted({row["group_id"] for row in rows})
    return BenchmarkCorpus(development, calibration, references, metadata, manifest["classes"])


def project_narratives(rows, version):
    return [NarrativeDocument(str(row["accession_number"]), str(row["group_id"]), version,
        narrative_digest(row["narrative"]), row["narrative"]) for row in sorted(rows, key=lambda row: row["accession_number"])]


def document_reference(document):
    return {key: field for key, field in asdict(document).items() if key != "narrative"}


def build_benchmark_index(corpus: BenchmarkCorpus, embedder):
    from hazard_worker.retrieval import LocalVectorIndex

    return LocalVectorIndex.build(corpus.development, embedder, corpus.metadata)
