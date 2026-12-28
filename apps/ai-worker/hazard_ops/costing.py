from decimal import Decimal

from hazard_ops.telemetry import fingerprint, token_usage


def estimate_cost(telemetry, rate_card):
    if telemetry.get("schema_version") != "hazard-telemetry.v1":
        raise ValueError("Expected hazard-telemetry.v1")
    identifiers = [execution["execution_id"] for execution in telemetry["executions"]]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("Duplicate cost execution")
    known = Decimal(0)
    attempts = unknown = completed = blocked = cached = inference_events = 0
    for execution in telemetry["executions"]:
        completed += execution["status"] == "completed"
        for event in execution["events"]:
            if event["node"] != "infer":
                continue
            inference_events += 1
            if event["budget_blocked"] or event["cache_hit"]:
                blocked += event["budget_blocked"]
                cached += event["cache_hit"]
                continue
            attempts += 1
            usage = token_usage(event["tokens"])
            quoted = rate_card.cost(usage)
            if quoted is None:
                unknown += 1
            else:
                known += quoted
    total = known if inference_events and not unknown else None
    return {"schema_version": "hazard-cost-estimate.v1", "currency": rate_card.currency,
            "rate_card": rate_card.metadata(), "known_subtotal": str(known),
            "total_estimate": str(total) if total is not None else None,
            "unknown_attempts": unknown, "inference_attempts": attempts,
            "blocked_calls": blocked, "cache_hits": cached,
            "execution_ids": sorted(identifiers), "telemetry_sha256": fingerprint(telemetry),
            "cost_per_structurally_completed": str(total / completed) if total is not None and completed else None,
            "cost_per_accepted": None,
            "scope": "Subtotal prices only attempts with complete token counts, including observed failures; total requires every call known. Excludes embedding, hardware, energy and invoice reconciliation"}
