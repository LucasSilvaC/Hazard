import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from hazard_worker.embeddings import OllamaEmbeddings
from hazard_worker.graph import AnalysisEngine, GraphConfig
from hazard_worker.inference import GenerationConfig, OllamaInference
from hazard_worker.provider import OllamaTransport, ProviderError


class ModelPin(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    model: str
    digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    server_version: str


class WorkerSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal["local-worker-config.v1"] = "local-worker-config.v1"
    base_url: str = "http://localhost:11434"
    timeout_seconds: float = 120
    embedding: ModelPin
    inference: ModelPin
    generation: dict = Field(default_factory=lambda: GenerationConfig().__dict__)
    graph: dict = Field(default_factory=lambda: GraphConfig().__dict__)

    @model_validator(mode="after")
    def validate_options(self):
        OllamaTransport(self.base_url, self.timeout_seconds)
        GenerationConfig(**self.generation)
        GraphConfig(**self.graph)
        return self


def load_settings(path):
    return WorkerSettings.model_validate_json(Path(path).read_text(encoding="utf-8"))


def configure(base_url, model, embedding_model, output):
    transport = OllamaTransport(base_url)
    pins = {}
    for kind, name in (("inference", model), ("embedding", embedding_model)):
        descriptor = transport.describe(name)
        pins[kind] = ModelPin(**{key: descriptor[key] for key in ModelPin.model_fields})
    settings = WorkerSettings(base_url=base_url, **pins)
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(settings.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n")
    return settings


def describe_pin(transport, pin):
    actual = transport.describe(pin.model, pin.digest)
    if actual["server_version"] != pin.server_version:
        raise ProviderError("server_version_mismatch")
    return actual


def create_embedder(settings):
    transport = OllamaTransport(settings.base_url, settings.timeout_seconds)
    descriptor = describe_pin(transport, settings.embedding)
    embedder = OllamaEmbeddings(transport, settings.embedding.model, settings.embedding.digest)
    embedder.metadata["server_version"] = descriptor["server_version"]
    return embedder


def create_engine(settings, index):
    transport = OllamaTransport(settings.base_url, settings.timeout_seconds)
    client = OllamaInference(transport, describe_pin(transport, settings.inference),
                             GenerationConfig(**settings.generation))
    return AnalysisEngine(client, index, GraphConfig(**settings.graph))
