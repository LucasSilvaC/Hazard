from copy import deepcopy
from dataclasses import asdict
from math import ceil
import re

from hazard_worker.contracts import AnalysisResult
from hazard_worker.graph import AnalysisEngine, GraphConfig
from hazard_worker.inference import GenerationConfig, InferenceReply, OllamaInference
from hazard_worker.provider import OllamaTransport
from hazard_worker.settings import create_embedder, describe_pin, load_settings

from hazard_queue.finops import DurableInference, PostgresFinOps, profile_fingerprint


class DeterministicInference:
    metadata = {"provider": "hazard_synthetic", "model": "deterministic.v1",
                "digest": "c" * 64, "generation": {"temperature": 0, "seed": 42}}

    def generate(self, request, similar_cases, feedback=None):
        match = re.search("fecho|panel fasteners", request.narrative, re.IGNORECASE)
        if match:
            quote = match.group(0)
            disposition = "determined"
            classification = {"label": "Aircraft", "evidence": [{"quote": quote}]}
            reasons = []
        else:
            disposition = "ambiguous"
            classification = None
            reasons = ["synthetic_profile"]
        proposal = {"schema_version": "analysis-proposal.v1", "report_id": request.report_id,
                    "narrative_version": request.narrative_version,
                    "narrative_sha256": request.narrative_sha256, "disposition": disposition,
                    "classification": classification, "factors": [], "uncertainty_reasons": reasons}
        return InferenceReply(proposal, {"input_tokens": 100, "output_tokens": 50})


class EmptyRetriever:
    metadata = {"kind": "empty.v1", "index_sha256": "d" * 64}

    def search(self, request, k=3):
        return []


class DurableAnalysisEngine:
    def __init__(self, engine):
        self.engine = engine
        self.provenance = deepcopy(engine.provenance)
        self.provenance["graph_version"] += "+budget-postgres.v1"
        self.provenance["graph_config"]["operations_policy"] = "budget-postgres.v1"

    def run(self, request):
        result = self.engine.run(request).model_dump(mode="json")
        result["graph_version"] = self.provenance["graph_version"]
        result["graph_config"] = deepcopy(self.provenance["graph_config"])
        if (result["status"] == "technical_failure" and result["errors"]
                and result["errors"][-1].get("code") == "budget_exhausted"):
            result.update(status="review_required", review_reasons=["budget_exhausted"])
            result["attempts"].append({"sequence": len(result["attempts"]) + 1,
                "node": "operations_finalize", "outcome": "review_required", "reason": "budget_exhausted"})
        return AnalysisResult.model_validate(result)


def build_engine_factory(dsn, profile_id, failpoint, before_provider_call):
    finops = PostgresFinOps(dsn)
    budget = finops.load_budget(profile_id)
    if profile_id == "deterministic.v1":
        base_client = DeterministicInference()
        retriever = EmptyRetriever()
        graph_config = GraphConfig()
    else:
        base_client, retriever, graph_config = configured_ollama()
    fingerprint = profile_fingerprint(profile_id, base_client.metadata, asdict(graph_config),
                                      retriever.metadata, budget)
    require_safe_lease(dsn, profile_id, graph_config, base_client, retriever)
    finops.bind_profile(profile_id, fingerprint)

    def create_engine(job_id, attempt_no):
        durable_client = DurableInference(base_client, finops, profile_id, job_id, attempt_no,
                                          budget, fingerprint, failpoint, before_provider_call)
        return DurableAnalysisEngine(AnalysisEngine(durable_client, retriever, graph_config))

    return create_engine


def configured_ollama():
    import os
    from pathlib import Path

    from hazard_worker.corpus import load_benchmark
    from hazard_worker.retrieval import LocalVectorIndex
    config_path = os.environ.get("HAZARD_WORKER_CONFIG")
    if not config_path:
        raise ValueError("HAZARD_WORKER_CONFIG is required for non-deterministic profiles")
    settings = load_settings(config_path)
    index_path = os.environ.get("HAZARD_INDEX")
    if index_path:
        manifest_path = os.environ.get("HAZARD_CORPUS_MANIFEST")
        if not manifest_path:
            raise ValueError("HAZARD_CORPUS_MANIFEST is required with HAZARD_INDEX")
        corpus = load_benchmark(Path(manifest_path))
        embedder = create_embedder(settings)
        retriever = LocalVectorIndex.load(Path(index_path), embedder, corpus.metadata)
    else:
        retriever = EmptyRetriever()
    transport = OllamaTransport(settings.base_url, settings.timeout_seconds)
    base_client = OllamaInference(transport, describe_pin(transport, settings.inference),
                                  GenerationConfig(**settings.generation))
    return base_client, retriever, GraphConfig(**settings.graph)


def require_safe_lease(dsn, profile_id, graph_config, client, retriever):
    if client.metadata.get("provider") != "ollama":
        return
    from hazard_queue.repository import QueueRepository
    profile = QueueRepository(dsn).profile(profile_id)
    timeout = float(client.metadata["timeout_seconds"])
    stages = graph_config.max_corrections + 1
    if not isinstance(retriever, EmptyRetriever):
        stages += 1
    # Each stage can check the model both before and after its provider request.
    minimum_seconds = ceil(stages * (graph_config.provider_retries + 1) * timeout * 3) + 5
    if profile is None or profile["lease_seconds"] < minimum_seconds:
        raise ValueError(f"Ollama profile lease_seconds must be at least {minimum_seconds}")
