from decimal import Decimal, InvalidOperation
from dataclasses import asdict, dataclass
from copy import deepcopy
from collections import OrderedDict
import hashlib
import json
from threading import Lock
from uuid import uuid4

from hazard_worker.provider import ProviderError
from hazard_worker.contracts import AnalysisResult
from hazard_worker.inference import InferenceReply
from hazard_worker.validation import validate_input, validate_proposal


class InferenceCache:
    def __init__(self, max_entries=1024):
        if type(max_entries) is not int or max_entries < 1:
            raise ValueError("max_entries must be a positive integer")
        self.max_entries = max_entries
        self._lock = Lock()
        self._entries = OrderedDict()

    def generate(self, key, request, operation):
        with self._lock:
            if key in self._entries:
                cached = deepcopy(self._entries[key])
                self._entries.move_to_end(key)
                return InferenceReply(cached.content,
                    {"prompt_eval_count": 0, "eval_count": 0, "cache_hit": True}, cached.raw_content)
            reply = operation()
            if validate_proposal(request, reply.content).valid:
                self._entries[key] = deepcopy(reply)
                if len(self._entries) > self.max_entries:
                    self._entries.popitem(last=False)
            return reply


class OperationsEngine:
    def __init__(self, engine):
        self.engine = engine
        self.provenance = deepcopy(engine.provenance)
        self.provenance["graph_version"] += "+budget-local.v1"
        self.provenance["graph_config"]["operations_policy"] = "budget-local.v1"

    def run(self, request):
        result = self.engine.run(request).model_dump(mode="json")
        result["graph_version"] = self.provenance["graph_version"]
        result["graph_config"] = deepcopy(self.provenance["graph_config"])
        if (result["status"] == "technical_failure" and result["errors"]
                and result["errors"][-1].get("node") == "infer"
                and result["errors"][-1].get("code") == "budget_exhausted"):
            result.update(status="review_required", review_reasons=["budget_exhausted"])
            result["attempts"].append({"sequence": len(result["attempts"]) + 1,
                "node": "operations_finalize", "outcome": "review_required", "reason": "budget_exhausted"})
        return AnalysisResult.model_validate(result)


@dataclass(frozen=True)
class RateCard:
    currency: str
    version: str
    input_per_million: Decimal
    output_per_million: Decimal

    def __post_init__(self):
        validate_currency(self.currency)
        if not isinstance(self.version, str) or not self.version.strip():
            raise ValueError("A price version is required")
        for name in ("input_per_million", "output_per_million"):
            object.__setattr__(self, name, money(getattr(self, name)))

    def cost(self, usage):
        if not isinstance(usage, dict):
            return None
        counts = []
        for input_name, output_name in (("prompt_eval_count", "eval_count"),
                                        ("input_tokens", "output_tokens"),
                                        ("prompt_tokens", "completion_tokens")):
            if input_name not in usage and output_name not in usage:
                continue
            if input_name not in usage or output_name not in usage:
                return None
            inputs, outputs = usage[input_name], usage[output_name]
            if any(type(count) is not int or count < 0 for count in (inputs, outputs)):
                return None
            counts.append((inputs, outputs))
        if not counts or len(set(counts)) != 1:
            return None
        inputs, outputs = counts[0]
        return (inputs * self.input_per_million + outputs * self.output_per_million) / 1_000_000

    def metadata(self):
        return {name: str(amount) if isinstance(amount, Decimal) else amount for name, amount in asdict(self).items()}


class BudgetedInference:
    def __init__(self, client, budget, rate_card, per_call_cap, namespace, cache=None):
        self.client = client
        self.budget = budget
        self.rate_card = rate_card
        self.per_call_cap = money(per_call_cap)
        if budget.currency != rate_card.currency:
            raise ValueError("Budget and rate card currency differ")
        if not self.per_call_cap and (rate_card.input_per_million or rate_card.output_per_million):
            raise ValueError("Nonzero prices require a positive reservation")
        if not isinstance(namespace, dict) or any(
                not isinstance(namespace.get(key), str) or not namespace[key].strip() for key in (
                "graph_version", "prompt_sha256", "index_version")):
            raise ValueError("Cache namespace needs graph, prompt and index versions")
        self.namespace = deepcopy(namespace)
        self.cache = cache

    @property
    def metadata(self):
        return deepcopy(self.client.metadata) | {"operations": {
            "policy_version": "budget-local.v1", "per_call_cap": str(self.per_call_cap),
            "rate_card": self.rate_card.metadata(), "budget_limit": str(self.budget.limit),
            "namespace": deepcopy(self.namespace), "cache_enabled": self.cache is not None}}

    def generate(self, request, similar_cases, feedback=None):
        request = validate_input(request)
        if self.cache is not None:
            context = {"request": request.model_dump(mode="json"), "cases": similar_cases,
                       "feedback": feedback, "configuration": self.metadata}
            encoded = json.dumps(context, sort_keys=True, ensure_ascii=False, allow_nan=False).encode("utf-8")
            key = hashlib.sha256(encoded).hexdigest()
            return self.cache.generate(key, request, lambda: self._call(request, similar_cases, feedback))
        return self._call(request, similar_cases, feedback)

    def _call(self, request, similar_cases, feedback):
        reservation = self.budget.reserve(self.per_call_cap)
        try:
            reply = self.client.generate(request, similar_cases, feedback=feedback)
            if not isinstance(reply, InferenceReply) or not isinstance(reply.usage, dict):
                raise ProviderError("invalid_inference_reply")
        except BaseException as error:
            self.budget.settle(reservation, self.rate_card.cost(getattr(error, "usage", None)))
            raise
        self.budget.settle(reservation, self.rate_card.cost(reply.usage))
        return reply


def money(amount):
    if isinstance(amount, (bool, float)):
        raise ValueError("Money requires an exact decimal string, integer or Decimal")
    try:
        parsed = Decimal(amount)
    except (InvalidOperation, TypeError, ValueError) as error:
        raise ValueError("Invalid money amount") from error
    if not parsed.is_finite() or parsed < 0:
        raise ValueError("Money must be finite and nonnegative")
    return parsed


def validate_currency(currency):
    if (not isinstance(currency, str) or len(currency) != 3
            or not currency.isascii() or not currency.isalpha() or not currency.isupper()):
        raise ValueError("Currency must be a three-letter uppercase code")


class Budget:
    def __init__(self, limit, currency):
        self.limit = money(limit)
        validate_currency(currency)
        self.currency = currency
        self._lock = Lock()
        self._reservations = {}
        self._spent = Decimal(0)
        self._held = Decimal(0)
        self._overrun = False

    def reserve(self, amount):
        amount = money(amount)
        with self._lock:
            if self._overrun or self._spent + self._held + amount > self.limit:
                raise ProviderError("budget_exhausted")
            reservation = uuid4().hex
            self._reservations[reservation] = {"cap": amount, "status": "reserved"}
            self._held += amount
            return reservation

    def settle(self, reservation, cost=None):
        cost = None if cost is None else money(cost)
        with self._lock:
            entry = self._reservations[reservation]
            if entry["status"] == "settled":
                raise ValueError("Reservation already settled")
            if cost is None:
                entry["status"] = "unknown"
                return
            self._held -= entry["cap"]
            self._spent += cost
            self._overrun = self._overrun or cost > entry["cap"]
            entry.update(status="settled", cost=cost)

    def summary(self):
        with self._lock:
            return {"currency": self.currency, "limit": str(self.limit), "spent": str(self._spent),
                    "held": str(self._held), "available": str(max(Decimal(0), self.limit - self._spent - self._held)),
                    "overrun": self._overrun or self._spent + self._held > self.limit,
                    "reservations": len(self._reservations),
                    "unknown_calls": sum(entry["status"] == "unknown" for entry in self._reservations.values()),
                    "pending_calls": sum(entry["status"] == "reserved" for entry in self._reservations.values())}

    def cost_per_accepted(self, accepted_count, criterion):
        if type(accepted_count) is not int or accepted_count < 0 or not isinstance(criterion, str) or not criterion.strip():
            raise ValueError("Acceptance needs a nonnegative count and explicit criterion")
        summary = self.summary()
        complete = not summary["unknown_calls"] and not summary["pending_calls"]
        ratio = Decimal(summary["spent"]) / accepted_count if accepted_count and complete else None
        return summary | {"acceptance_criterion": criterion, "accepted_count": accepted_count,
                          "cost_per_accepted": str(ratio) if ratio is not None else None}
