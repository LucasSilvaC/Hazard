import hashlib
import json
import time
import uuid
from dataclasses import asdict, dataclass
from functools import partial
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from hazard_worker.contracts import AnalysisResult, NarrativeReference
from hazard_worker.inference import PROMPT_SHA256, PROMPT_VERSION
from hazard_worker.provider import ProviderError
from hazard_worker.validation import validate_input, validate_proposal


GRAPH_VERSION = "hazard-analysis.v3"


@dataclass(frozen=True)
class GraphConfig:
    max_corrections: int = 1
    provider_retries: int = 1
    retrieval_k: int = 3

    def __post_init__(self):
        if any(type(limit) is not int for limit in (self.max_corrections, self.provider_retries, self.retrieval_k)):
            raise ValueError("Graph limits must be exact integers")
        if not 0 <= self.max_corrections <= 5 or not 0 <= self.provider_retries <= 3:
            raise ValueError("Invalid correction or retry limit")
        if not 1 <= self.retrieval_k <= 20:
            raise ValueError("retrieval_k must be between 1 and 20")


class GraphState(TypedDict, total=False):
    request: object
    cases: list
    reply: object
    validation: object
    attempts: list
    errors: list
    corrections: int
    failed: bool
    result: object


def event(state, node, **fields):
    return state["attempts"] + [{"sequence": len(state["attempts"]) + 1, "node": node,
                                 "correction": state["corrections"], **fields}]


def call_boundary(state, node, operation, retries):
    attempts = list(state["attempts"])
    errors = list(state["errors"])
    for number in range(1, retries + 2):
        started = time.perf_counter()
        try:
            response = operation()
        except Exception as exception:
            error = exception if isinstance(exception, ProviderError) else ProviderError(
                f"{node}_boundary_error")
            failure = {"node": node, "code": error.code, "retryable": error.retryable,
                       "technical_attempt": number, "correction": state["corrections"]}
            errors.append(failure)
            attempts.append({"sequence": len(attempts) + 1, "outcome": "provider_error", **failure,
                             "elapsed_seconds": time.perf_counter() - started})
            if error.raw_content is not None:
                attempts[-1].update(response=error.raw_content, usage=error.usage or {},
                    output_sha256=hashlib.sha256(error.raw_content.encode("utf-8")).hexdigest())
            if not error.retryable:
                break
        else:
            attempts.append({"sequence": len(attempts) + 1, "node": node, "outcome": "success",
                             "technical_attempt": number, "correction": state["corrections"],
                             "elapsed_seconds": time.perf_counter() - started})
            return response, {"attempts": attempts, "errors": errors, "failed": False}
    return None, {"attempts": attempts, "errors": errors, "failed": True}


def retrieve(state, retriever, graph_config):
    cases, updates = call_boundary(state, "retrieve", lambda: retriever.search(
        state["request"], k=graph_config.retrieval_k), graph_config.provider_retries)
    if not updates["failed"]:
        updates["attempts"][-1]["cases"] = len(cases)
        updates["cases"] = cases
    return updates


def infer(state, client, graph_config):
    feedback = None
    if state["corrections"]:
        feedback = {"previous_output": state["reply"].content,
                    "issues": [issue.model_dump() for issue in state["validation"].issues]}
    reply, updates = call_boundary(state, "infer", lambda: client.generate(
        state["request"], state["cases"], feedback=feedback), graph_config.provider_retries)
    if updates["failed"]:
        return updates
    response = reply.raw_content if reply.raw_content is not None else reply.content
    encoded = response if isinstance(response, str) else json.dumps(response, sort_keys=True)
    updates["attempts"][-1].update(usage=reply.usage,
            output_sha256=hashlib.sha256(encoded.encode("utf-8")).hexdigest(), response=response)
    return updates | {"reply": reply}


def validate(state):
    report = validate_proposal(state["request"], state["reply"].content)
    return {"validation": report, "attempts": event(state, "validate", outcome="valid" if report.valid else "invalid",
            issues=[issue.model_dump() for issue in report.issues])}


def route_validation(state, graph_config):
    if not state["validation"].valid and state["corrections"] < graph_config.max_corrections:
        return "correct"
    return "finalize"


def correct(state):
    return {"corrections": state["corrections"] + 1,
            "attempts": event(state, "correct", outcome="scheduled")}


def finalize(state, client, retriever, graph_config):
    report = state.get("validation")
    proposal = report.proposal if report else None
    reasons = []
    if state["failed"]:
        status = "technical_failure"
    elif not report.valid:
        reasons = list(dict.fromkeys(issue.code for issue in report.issues)) + ["corrections_exhausted"]
    elif proposal.disposition != "determined":
        reasons = [proposal.disposition, *proposal.uncertainty_reasons]
    elif proposal.uncertainty_reasons:
        reasons = ["ambiguous", *proposal.uncertainty_reasons]
    if not state["failed"]:
        status = "review_required" if reasons else "completed"
    reference = {field: getattr(state["request"], field) for field in NarrativeReference.model_fields}
    result = AnalysisResult(
        execution_id=str(uuid.uuid4()), input=NarrativeReference(**reference),
        graph_version=GRAPH_VERSION, graph_config=asdict(graph_config),
        prompt_version=PROMPT_VERSION, prompt_sha256=PROMPT_SHA256, inference_config=client.metadata,
        retrieval={"index": retriever.metadata, "cases": [{key: case[key] for key in (
            "report_id", "group_id", "narrative_version", "narrative_sha256", "score") if key in case}
            for case in state["cases"]]},
        status=status, published=proposal if status == "completed" else None,
        review_reasons=reasons, errors=state["errors"],
        attempts=event(state, "finalize", outcome=status))
    return {"result": result}


class AnalysisEngine:
    def __init__(self, client, retriever, config=None):
        self.config = config or GraphConfig()
        self.provenance = {"graph_version": GRAPH_VERSION, "graph_config": asdict(self.config),
                           "prompt_version": PROMPT_VERSION, "prompt_sha256": PROMPT_SHA256,
                           "inference_config": client.metadata, "index": retriever.metadata}
        graph = StateGraph(GraphState)
        graph.add_node("retrieve", partial(retrieve, retriever=retriever, graph_config=self.config))
        graph.add_node("infer", partial(infer, client=client, graph_config=self.config))
        graph.add_node("validate", validate)
        graph.add_node("correct", correct)
        graph.add_node("finalize", partial(finalize, client=client, retriever=retriever, graph_config=self.config))
        graph.add_edge(START, "retrieve")
        graph.add_conditional_edges("retrieve", lambda state: "finalize" if state["failed"] else "infer")
        graph.add_conditional_edges("infer", lambda state: "finalize" if state["failed"] else "validate")
        graph.add_conditional_edges("validate", partial(route_validation, graph_config=self.config))
        graph.add_edge("correct", "infer")
        graph.add_edge("finalize", END)
        self.graph = graph.compile()

    def run(self, raw):
        request = validate_input(raw)
        state = self.graph.invoke({"request": request, "attempts": [], "errors": [], "corrections": 0,
                                   "cases": [], "failed": False},
                                  {"recursion_limit": 8 + 3 * self.config.max_corrections})
        return state["result"]
