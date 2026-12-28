from hazard_ops.costing import estimate_cost
from hazard_ops.finops import RateCard
from hazard_ops.telemetry import summarize
from test_ops_telemetry import sample_result


def test_cost_estimate_has_exact_versioned_price_and_no_accepted_analysis_claim():
    telemetry = summarize([sample_result()])
    report = estimate_cost(telemetry, RateCard("USD", "synthetic.v1", "1", "2"))
    assert report["known_subtotal"] == "0.00002"
    assert report["total_estimate"] == "0.00002"
    assert report["cost_per_accepted"] is None
    assert report["rate_card"]["version"] == "synthetic.v1"


def test_unobserved_failed_call_keeps_total_unknown_instead_of_assuming_free():
    result = sample_result().model_dump()
    result["attempts"].insert(0, {"node": "infer", "outcome": "provider_error"})
    report = estimate_cost(summarize([result]), RateCard("USD", "synthetic.v1", "1", "2"))
    assert report["unknown_attempts"] == 1
    assert report["known_subtotal"] == "0.00002"
    assert report["total_estimate"] is None


def test_budget_block_does_not_become_unknown_provider_consumption():
    result = sample_result().model_dump()
    result["attempts"][1] = {"node": "infer", "outcome": "provider_error", "code": "budget_exhausted"}
    telemetry = summarize([result])
    assert telemetry["inference_attempts_with_unknown_usage"] == 0
    report = estimate_cost(telemetry, RateCard("USD", "synthetic.v1", "1", "2"))
    assert report["total_estimate"] == "0"
    assert report["inference_attempts"] == 0
    assert report["blocked_calls"] == 1
