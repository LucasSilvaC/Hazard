from collections import Counter

from hazard_ops.telemetry import fingerprint


def compare(runs):
    if not runs:
        raise ValueError("At least one run is required")
    rows = []
    names = set()
    cohort = None
    for run in runs:
        name = run["name"]
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError("Run names must be nonempty and unique")
        names.add(name)
        evaluation = run["evaluation"]
        identity = (evaluation["cohort_sha256"], evaluation["expected"], evaluation["classes"])
        if cohort is not None and identity != cohort:
            raise ValueError("Comparisons require identical references, taxonomy and denominator")
        cohort = identity
        telemetry = run.get("telemetry")
        if telemetry is not None:
            if telemetry.get("schema_version") != "hazard-telemetry.v1":
                raise ValueError("Expected hazard-telemetry.v1")
            ids = [execution["execution_id"] for execution in telemetry["executions"]]
            if len(ids) != len(set(ids)) or sorted(ids) != sorted(evaluation["execution_ids"]):
                raise ValueError("Telemetry must describe the evaluated executions exactly")
            if any(execution["configuration_sha256"] != evaluation["configuration_sha256"]
                   for execution in telemetry["executions"]):
                raise ValueError("Telemetry configuration differs from evaluation")
            states = Counter(execution["status"] for execution in telemetry["executions"])
            if any(states.get(status, 0) != count for status, count in
                   evaluation["status_counts"].items() if status != "missing"):
                raise ValueError("Telemetry states differ from evaluation")
        cost = run.get("cost")
        if cost is not None and (telemetry is None
                                 or cost.get("telemetry_sha256") != fingerprint(telemetry)
                                 or cost.get("execution_ids") != sorted(evaluation["execution_ids"])):
            raise ValueError("Cost estimate must identify this exact telemetry and execution set")
        rows.append({"name": name, "status": evaluation["status"],
                     "submitted": evaluation["submitted"], "expected": evaluation["expected"],
                     "coverage": evaluation["coverage"], "metrics": evaluation["metrics"],
                     "configuration_sha256": evaluation.get("configuration_sha256"),
                     "latency": telemetry["latency"] if telemetry else None,
                     "usage": telemetry["usage"] if telemetry else None,
                     "cost": cost if cost is not None else {"amount": None, "status": "not_reconciled"}})
    return {"schema_version": "hazard-comparison.v1", "cohort_sha256": cohort[0],
            "expected": cohort[1], "classes": cohort[2], "runs": rows,
            "inputs_sha256": fingerprint(runs),
            "interpretation": "Descriptive comparison; no release threshold, winner or semantic acceptance inferred"}
