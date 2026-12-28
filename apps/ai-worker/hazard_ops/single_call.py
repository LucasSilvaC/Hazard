import hashlib
import json
import time
from dataclasses import asdict, dataclass

from hazard_worker.graph import finalize, validate
from hazard_worker.inference import PROMPT_SHA256, PROMPT_VERSION
from hazard_worker.provider import ProviderError
from hazard_worker.validation import validate_input


SINGLE_CALL_VERSION = "hazard-single-call.v1"
NO_INDEX = {"kind": "none", "version": "single-call.v1"}


@dataclass(frozen=True)
class SingleCallConfig:
    max_corrections: int = 0
    provider_retries: int = 0
    retrieval_k: int = 0


class NoRetrieval:
    metadata = NO_INDEX


def single_infer(state, client):
    started = time.perf_counter()
    attempt = {"sequence": 1, "node": "infer", "technical_attempt": 1, "correction": 0}
    try:
        reply = client.generate(state["request"], [], feedback=None)
    except Exception as exception:
        error = exception if isinstance(exception, ProviderError) else ProviderError("infer_boundary_error")
        failure = {"node": "infer", "code": error.code, "retryable": error.retryable,
                   "technical_attempt": 1, "correction": 0}
        attempt.update(outcome="provider_error", **failure)
        if error.usage is not None:
            attempt["usage"] = error.usage
        response = error.raw_content
        updates = {"failed": True, "errors": [failure]}
    else:
        attempt.update(outcome="success", usage=reply.usage)
        response = reply.raw_content if reply.raw_content is not None else reply.content
        updates = {"failed": False, "reply": reply}
    attempt["elapsed_seconds"] = time.perf_counter() - started
    if response is not None:
        encoded = response if isinstance(response, str) else json.dumps(response, sort_keys=True)
        attempt.update(response=response, output_sha256=hashlib.sha256(encoded.encode("utf-8")).hexdigest())
    return updates | {"attempts": [attempt]}


class SingleCallEngine:
    def __init__(self, client):
        self.client = client
        self.config = SingleCallConfig()
        self.provenance = {"graph_version": SINGLE_CALL_VERSION, "graph_config": asdict(self.config),
                           "prompt_version": PROMPT_VERSION, "prompt_sha256": PROMPT_SHA256,
                           "inference_config": client.metadata, "index": NO_INDEX.copy()}

    def run(self, raw):
        state = {"request": validate_input(raw), "attempts": [], "errors": [], "corrections": 0,
                 "cases": [], "failed": False}
        state.update(single_infer(state, self.client))
        if not state["failed"]:
            state.update(validate(state))
        result = finalize(state, self.client, NoRetrieval(), self.config)["result"]
        return result.model_copy(update={"graph_version": SINGLE_CALL_VERSION})
