import hashlib
import json
import math
from collections import Counter

from hazard_worker.contracts import AnalysisResult


TOKEN_ALIASES = {"input_tokens": ("input_tokens", "prompt_eval_count", "prompt_tokens"),
                 "output_tokens": ("output_tokens", "eval_count", "completion_tokens")}


def fingerprint(configuration):
    encoded = json.dumps(configuration, sort_keys=True, ensure_ascii=False, allow_nan=False,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def token_usage(usage):
    if not isinstance(usage, dict):
        raise ValueError("Token usage must be an object")
    tokens = {}
    for name, aliases in TOKEN_ALIASES.items():
        supplied = [usage[alias] for alias in aliases if alias in usage]
        if any(count is not None and (type(count) is not int or count < 0) for count in supplied):
            raise ValueError("Token counts must be nonnegative exact integers")
        if len(set(supplied)) > 1:
            raise ValueError("Conflicting token counts")
        tokens[name] = supplied[0] if supplied else None
    return tokens


def operation_events(result):
    events = []
    for attempt in result.attempts:
        node = attempt.get("node")
        if node not in {"retrieve", "infer", "validate", "correct", "finalize", "operations_finalize"}:
            node = "other"
        outcome = attempt.get("outcome")
        if outcome not in {"success", "provider_error", "valid", "invalid", "scheduled",
                           "completed", "review_required", "technical_failure", "budget_exhausted"}:
            outcome = "other"
        elapsed = attempt.get("elapsed_seconds")
        if elapsed is not None and (type(elapsed) not in (int, float)
                                   or not math.isfinite(elapsed) or elapsed < 0):
            raise ValueError("Latency must be finite and nonnegative")
        usage = token_usage(attempt.get("usage", {})) if node == "infer" else {}
        cache_hit = node == "infer" and attempt.get("usage", {}).get("cache_hit") is True
        blocked = node == "infer" and attempt.get("code") == "budget_exhausted"
        events.append({"node": node, "outcome": outcome, "elapsed_seconds": elapsed,
                       "tokens": usage, "provider_call": node == "infer" and not blocked and not cache_hit,
                       "cache_hit": cache_hit, "budget_blocked": blocked})
    return events


def latency_summary(samples):
    ordered = sorted(samples)

    def percentile(fraction):
        if not ordered:
            return None
        position = (len(ordered) - 1) * fraction
        lower = int(position)
        upper = min(lower + 1, len(ordered) - 1)
        return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)

    return {"observations": len(ordered), "sum_seconds": sum(ordered),
            "p50_seconds": percentile(0.5), "p95_seconds": percentile(0.95)}


def summarize(results):
    executions = []
    seen = set()
    counts = Counter()
    calls = Counter()
    tokens = Counter({"input_tokens": 0, "output_tokens": 0})
    unknown_usage = 0
    latencies = []
    for raw in results:
        result = AnalysisResult.model_validate(raw.model_dump() if isinstance(raw, AnalysisResult) else raw)
        if result.execution_id in seen:
            raise ValueError("Duplicate execution in telemetry")
        seen.add(result.execution_id)
        events = operation_events(result)
        configuration = {name: getattr(result, name) for name in (
            "graph_version", "graph_config", "prompt_version", "prompt_sha256", "inference_config")}
        configuration["index"] = result.retrieval.get("index")
        counts[result.status] += 1
        for event in events:
            calls[event["node"]] += 1
            if event["node"] == "infer":
                unknown_usage += event["provider_call"] and any(count is None for count in event["tokens"].values())
                tokens.update({name: count for name, count in event["tokens"].items() if count is not None})
            if event["elapsed_seconds"] is not None:
                latencies.append(event["elapsed_seconds"])
        executions.append({"execution_id": result.execution_id,
                           "reference_sha256": fingerprint(result.input.model_dump()),
                           "configuration_sha256": fingerprint(configuration),
                           "status": result.status, "errors": len(result.errors), "events": events})
    return {"schema_version": "hazard-telemetry.v1", "executions": executions,
            "counts": dict(counts), "calls": dict(calls), "usage": dict(tokens),
            "inference_attempts_with_unknown_usage": unknown_usage,
            "latency": latency_summary(latencies),
            "scope": "Measured graph operation boundaries; excludes unmeasured orchestration and embedding token use",
            "cost": {"amount": None, "status": "not_measured"}}
