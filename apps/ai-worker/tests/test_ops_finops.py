from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest

from hazard_ops.finops import Budget, RateCard, BudgetedInference, InferenceCache, OperationsEngine
from hazard_worker.graph import AnalysisEngine
from hazard_worker.contracts import make_input
from hazard_worker.inference import InferenceReply
from hazard_worker.provider import ProviderError


def test_concurrent_calls_cannot_reserve_more_than_shared_budget():
    budget = Budget("1.00", "USD")

    def reserve():
        try:
            return budget.reserve("0.60")
        except ProviderError as error:
            assert error.code == "budget_exhausted"
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        reservations = list(pool.map(lambda _: reserve(), range(8)))
    assert len([reservation for reservation in reservations if reservation]) == 1
    assert budget.summary()["held"] == "0.60"


def test_known_usage_releases_unused_reservation_and_unknown_usage_keeps_cap():
    budget = Budget("1.00", "USD")
    first = budget.reserve("0.60")
    budget.settle(first, "0.15")
    second = budget.reserve("0.80")
    budget.settle(second)
    assert budget.summary()["spent"] == "0.15"
    assert budget.summary()["held"] == "0.80"
    assert budget.summary()["unknown_calls"] == 1
    with pytest.raises(ProviderError, match="budget_exhausted"):
        budget.reserve("0.10")


class SyntheticClient:
    metadata = {"model": "synthetic", "digest": "a" * 64, "generation": {"temperature": 0}}

    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = 0

    def generate(self, request, similar_cases, feedback=None):
        self.calls += 1
        response = next(self.responses)
        if isinstance(response, BaseException):
            raise response
        return response


def test_adapter_prices_returned_usage_and_blocks_provider_before_call():
    client = SyntheticClient([InferenceReply({}, {"prompt_eval_count": 100, "eval_count": 50})])
    budget = Budget("0.01", "USD")
    rates = RateCard("USD", "synthetic-v1", "10", "20")
    adapter = BudgetedInference(client, budget, rates, "0.01", namespace={
        "graph_version": "test-v1", "prompt_sha256": "b" * 64, "index_version": "i-v1"})
    request = make_input("synthetic", "g1", "v1", "Panel was loose.")
    adapter.generate(request, [])
    assert budget.summary()["spent"] == "0.002"
    with pytest.raises(ProviderError, match="budget_exhausted"):
        adapter.generate(request, [])
    assert client.calls == 1


def test_conflicting_usage_aliases_keep_consumption_unknown():
    rates = RateCard("USD", "test", "10", "20")
    assert rates.cost({"prompt_eval_count": 10, "eval_count": 5,
                       "input_tokens": 100, "output_tokens": 50}) is None


class SyntheticRetriever:
    metadata = {"kind": "synthetic"}

    def search(self, request, k=3):
        return []


def test_budget_exhaustion_routes_to_review_and_preserves_auditable_error():
    client = SyntheticClient([])
    budget = Budget("0", "USD")
    adapter = BudgetedInference(client, budget, RateCard("USD", "test", "1", "1"), "0.01",
                               {"graph_version": "g1", "prompt_sha256": "p1", "index_version": "i1"})
    engine = OperationsEngine(AnalysisEngine(adapter, SyntheticRetriever()))
    result = engine.run(make_input("synthetic", "g1", "v1", "Panel was loose."))
    assert result.status == "review_required"
    assert result.review_reasons == ["budget_exhausted"]
    assert result.published is None
    assert result.errors[-1]["code"] == "budget_exhausted"
    assert result.graph_version.endswith("+budget-local.v1")
    assert result.graph_config["operations_policy"] == "budget-local.v1"
    assert client.calls == 0


def proposal(request):
    return {"schema_version": "analysis-proposal.v1", "report_id": request.report_id,
            "narrative_version": request.narrative_version, "narrative_sha256": request.narrative_sha256,
            "disposition": "determined", "classification": {"label": "Aircraft", "evidence": [
                {"quote": "Panel was loose."}]}, "factors": [], "uncertainty_reasons": []}


def test_cache_reuses_valid_response_without_spending_or_recounting_provider_tokens():
    request = make_input("synthetic", "g1", "v1", "Panel was loose.")
    client = SyntheticClient([InferenceReply(proposal(request), {"input_tokens": 100, "output_tokens": 50})])
    budget = Budget("0.01", "USD")
    adapter = BudgetedInference(client, budget, RateCard("USD", "test", "10", "20"), "0.01",
                               {"graph_version": "g1", "prompt_sha256": "p1", "index_version": "i1"},
                               cache=InferenceCache())
    first = adapter.generate(request, [])
    first.content["classification"]["label"] = "Documentation"
    second = adapter.generate(request, [])
    assert second.content["classification"]["label"] == "Aircraft"
    assert second.usage == {"prompt_eval_count": 0, "eval_count": 0, "cache_hit": True}
    assert client.calls == 1
    assert budget.summary()["spent"] == "0.002"


def test_cost_per_acceptance_is_undefined_for_zero_acceptance_or_unknown_spend():
    budget = Budget("1", "USD")
    first = budget.reserve("0.5")
    budget.settle(first, "0.2")
    assert budget.cost_per_accepted(0, "synthetic-rubric.v1")["cost_per_accepted"] is None
    assert budget.cost_per_accepted(2, "synthetic-rubric.v1")["cost_per_accepted"] == "0.1"
    second = budget.reserve("0.5")
    budget.settle(second)
    assert budget.cost_per_accepted(2, "synthetic-rubric.v1")["cost_per_accepted"] is None


def test_failed_provider_attempts_are_charged_when_usage_is_known_and_held_otherwise():
    request = make_input("synthetic", "g1", "v1", "Panel was loose.")
    client = SyntheticClient([ProviderError("output_limit", usage={"input_tokens": 100, "output_tokens": 50}),
                              ProviderError("timeout", retryable=True)])
    budget = Budget("0.02", "USD")
    adapter = BudgetedInference(client, budget, RateCard("USD", "test", "10", "20"), "0.01",
                               {"graph_version": "g1", "prompt_sha256": "p1", "index_version": "i1"})
    with pytest.raises(ProviderError, match="output_limit"):
        adapter.generate(request, [])
    with pytest.raises(ProviderError, match="timeout"):
        adapter.generate(request, [])
    assert budget.summary()["spent"] == "0.002"
    assert budget.summary()["held"] == "0.01"
    assert budget.summary()["unknown_calls"] == 1
    assert client.calls == 2


def test_cost_over_cap_halts_future_calls_even_with_remaining_total_budget():
    budget = Budget("10", "USD")
    reservation = budget.reserve("1")
    budget.settle(reservation, "2")
    assert budget.summary()["overrun"] is True
    assert budget.summary()["spent"] == "2"
    with pytest.raises(ProviderError, match="budget_exhausted"):
        budget.reserve("1")


@pytest.mark.parametrize("amount", [True, 0.1, "NaN", "Infinity", "-0.01", None])
def test_invalid_financial_amounts_are_rejected_before_reservation(amount):
    with pytest.raises(ValueError):
        Budget(amount, "USD")
    with pytest.raises(ValueError):
        Budget("1", "USD").reserve(amount)
    with pytest.raises(ValueError):
        RateCard("USD", "v1", amount, "0")


@pytest.mark.parametrize("usage", [{}, {"input_tokens": 1}, {"input_tokens": True, "output_tokens": 1},
                                  {"input_tokens": 1, "output_tokens": -1},
                                  {"input_tokens": 1.5, "output_tokens": 1},
                                  {"input_tokens": 1, "output_tokens": 1, "eval_count": 5}])
def test_unusable_usage_cannot_be_interpreted_as_free(usage):
    assert RateCard("USD", "v1", "0", "0").cost(usage) is None


def test_unknown_reservation_can_be_reconciled_once_and_retains_exact_cents():
    budget = Budget("0.30", "USD")
    first = budget.reserve("0.10")
    budget.settle(first)
    budget.settle(first, "0.10")
    second = budget.reserve("0.20")
    budget.settle(second, "0.20")
    assert budget.summary()["spent"] == "0.30"
    assert budget.summary()["available"] == "0"
    with pytest.raises(ValueError, match="already settled"):
        budget.settle(second, "0")


@pytest.mark.parametrize("changed", ["graph_version", "prompt_sha256", "index_version", "model",
                                   "generation", "narrative_version", "narrative", "report_id",
                                   "similar_cases", "feedback", "prices"])
def test_cache_invalidates_when_analysis_inputs_or_versions_change(changed):
    request = make_input("synthetic", "g1", "v1", "Panel was loose.")
    client = SyntheticClient([InferenceReply(proposal(request), {"input_tokens": 1, "output_tokens": 1}),
                              InferenceReply(proposal(request), {"input_tokens": 1, "output_tokens": 1})])
    client.metadata = deepcopy(client.metadata)
    budget = Budget("10", "USD")
    namespace = {"graph_version": "g1", "prompt_sha256": "p1", "index_version": "i1"}
    rates = RateCard("USD", "v1", "1", "1")
    cache = InferenceCache()
    BudgetedInference(client, budget, rates, "1", namespace, cache).generate(request, [])
    cases, feedback = [], None
    if changed in namespace:
        namespace[changed] += "-changed"
    elif changed in {"model", "generation"}:
        client.metadata[changed] = "changed"
    elif changed == "similar_cases":
        cases = [{"narrative": "Another panel was loose.", "report_id": "another"}]
    elif changed == "feedback":
        feedback = {"issues": [{"code": "quote_not_found"}]}
    elif changed == "prices":
        rates = RateCard("USD", "v2", "1", "1")
    else:
        document = request.model_dump()
        document[changed] += "-changed"
        request = make_input(document["report_id"], document["group_id"], document["narrative_version"], document["narrative"])
    BudgetedInference(client, budget, rates, "1", namespace, cache).generate(request, cases, feedback)
    assert client.calls == 2


def test_parallel_identical_requests_share_one_cached_provider_call():
    request = make_input("synthetic", "g1", "v1", "Panel was loose.")
    client = SyntheticClient([InferenceReply(proposal(request), {"input_tokens": 100, "output_tokens": 50})])
    budget = Budget("1", "USD")
    adapter = BudgetedInference(client, budget, RateCard("USD", "v1", "10", "20"), "1",
                               {"graph_version": "g1", "prompt_sha256": "p1", "index_version": "i1"},
                               cache=InferenceCache())
    with ThreadPoolExecutor(max_workers=8) as pool:
        replies = list(pool.map(lambda _: adapter.generate(request, []), range(8)))
    assert client.calls == 1
    assert sum(reply.usage.get("cache_hit", False) for reply in replies) == 7
    assert budget.summary()["spent"] == "0.002"


def test_invalid_evidence_is_not_cached_and_correction_is_separately_budgeted():
    request = make_input("synthetic", "g1", "v1", "Panel was loose.")
    invalid = proposal(request)
    invalid["classification"]["evidence"] = [{"quote": "Invented"}]
    client = SyntheticClient([InferenceReply(invalid, {"input_tokens": 100, "output_tokens": 50}),
                              InferenceReply(proposal(request), {"input_tokens": 100, "output_tokens": 50})])
    budget = Budget("1", "USD")
    adapter = BudgetedInference(client, budget, RateCard("USD", "v1", "10", "20"), "0.01",
                               {"graph_version": "g1", "prompt_sha256": "p1", "index_version": "i1"},
                               cache=InferenceCache())
    result = OperationsEngine(AnalysisEngine(adapter, SyntheticRetriever())).run(request)
    assert result.status == "completed"
    assert result.published.classification.evidence[0].quote == "Panel was loose."
    assert client.calls == 2
    assert budget.summary()["spent"] == "0.004"
    assert budget.summary()["reservations"] == 2


def test_cache_rejects_invalid_proposal_even_for_identical_repeated_request():
    request = make_input("synthetic", "g1", "v1", "Panel was loose.")
    client = SyntheticClient([InferenceReply({}, {}), InferenceReply({}, {})])
    budget = Budget("2", "USD")
    adapter = BudgetedInference(client, budget, RateCard("USD", "v1", "10", "20"), "1",
                               {"graph_version": "g1", "prompt_sha256": "p1", "index_version": "i1"},
                               cache=InferenceCache())
    adapter.generate(request, [])
    adapter.generate(request, [])
    assert client.calls == 2
    assert budget.summary()["unknown_calls"] == 2


def test_invalid_inference_reply_retains_unknown_spend_and_raises_a_technical_error():
    client = SyntheticClient([None])
    budget = Budget("1", "USD")
    adapter = BudgetedInference(client, budget, RateCard("USD", "v1", "10", "20"), "1",
                               {"graph_version": "g1", "prompt_sha256": "p1", "index_version": "i1"})
    with pytest.raises(ProviderError, match="invalid_inference_reply"):
        adapter.generate(make_input("synthetic", "g1", "v1", "Panel was loose."), [])
    assert budget.summary()["unknown_calls"] == 1
    assert budget.summary()["held"] == "1"


def test_zero_reservation_requires_explicitly_free_rate_card():
    client = SyntheticClient([])
    namespace = {"graph_version": "g1", "prompt_sha256": "p1", "index_version": "i1"}
    with pytest.raises(ValueError, match="positive reservation"):
        BudgetedInference(client, Budget("0", "USD"), RateCard("USD", "v1", "1", "0"), "0", namespace)
    assert client.calls == 0


@pytest.mark.parametrize("version", [{"version": "v1"}, ["v1"], 1, True, " "])
def test_namespace_version_fields_require_nonempty_strings(version):
    with pytest.raises(ValueError, match="versions"):
        BudgetedInference(SyntheticClient([]), Budget("1", "USD"), RateCard("USD", "v1", "1", "1"), "1",
                          {"graph_version": version, "prompt_sha256": "p1", "index_version": "i1"})
