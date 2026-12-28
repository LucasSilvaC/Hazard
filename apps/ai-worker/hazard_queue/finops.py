from copy import deepcopy
import hashlib
import json
from decimal import Decimal
from uuid import uuid4

from psycopg.types.json import Jsonb

from hazard_ops.finops import RateCard
from hazard_worker.contracts import AnalysisProposal, AnalysisResult
from hazard_worker.graph import GRAPH_VERSION
from hazard_worker.inference import PROMPT_SHA256, PROMPT_VERSION
from hazard_worker.provider import ProviderError
from hazard_worker.validation import validate_proposal


def canonical_bytes(payload):
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def profile_fingerprint(profile_id, client_metadata, graph_config, retrieval_metadata, budget):
    configuration = {"profile_id": profile_id, "client": client_metadata, "graph_version": GRAPH_VERSION,
                     "graph": graph_config, "prompt_version": PROMPT_VERSION,
                     "prompt_sha256": PROMPT_SHA256,
                     "proposal_schema": AnalysisProposal.model_json_schema(),
                     "result_schema": AnalysisResult.model_json_schema(),
                     "retrieval": retrieval_metadata, "budget": budget,
                     "operations_version": "budget-postgres.v1"}
    return hashlib.sha256(canonical_bytes(configuration)).hexdigest()


class DurableInference:
    def __init__(self, client, repository, profile_id, job_id, attempt_no, budget, fingerprint,
                 failpoint=None, before_provider_call=None):
        self.client = client
        self.repository = repository
        self.profile_id = profile_id
        self.job_id = job_id
        self.attempt_no = attempt_no
        self.fingerprint = fingerprint
        self.failpoint = failpoint or no_op
        self.before_provider_call = before_provider_call
        self.rate_card = RateCard(budget["currency"], budget["rate_card_version"],
                                  budget["input_per_million"], budget["output_per_million"])
        self.metadata = deepcopy(client.metadata) | {"operations": {
            "policy_version": "budget-postgres.v1", "profile_id": profile_id,
            "profile_fingerprint": fingerprint, "budget_limit": str(budget["budget_limit"]),
            "per_call_cap": str(budget["per_call_cap"]), "rate_card": self.rate_card.metadata(),
            "cache_enabled": True}}

    def generate(self, request, similar_cases, feedback=None):
        context = {"request": request.model_dump(mode="json"), "cases": similar_cases,
                   "feedback": feedback, "configuration": self.metadata}
        cache_key = hashlib.sha256(canonical_bytes(context)).hexdigest()
        cached = self.repository.cached_reply(self.profile_id, cache_key)
        if cached is not None:
            return cached
        call_id = uuid4()
        self.repository.reserve_call(self.profile_id, self.job_id, self.attempt_no, cache_key,
                                     call_id, self.fingerprint)
        if self.before_provider_call is not None:
            self.before_provider_call(str(call_id), cache_key)
        try:
            reply = self.client.generate(request, similar_cases, feedback=feedback)
        except ProviderError as error:
            self._settle(call_id, None, error.usage, False)
            raise
        except Exception:
            self.repository.mark_call_unknown(call_id)
            raise
        self.failpoint("after_provider_response_before_settlement")
        if not hasattr(reply, "usage") or not isinstance(reply.usage, dict) or not hasattr(reply, "content"):
            self.repository.mark_call_unknown(call_id)
            raise ProviderError("invalid_inference_reply")
        valid = validate_proposal(request, reply.content).valid
        self._settle(call_id, reply.content, reply.usage, valid)
        return reply

    def _settle(self, call_id, content, usage, cache_valid):
        cost = self.rate_card.cost(usage)
        self.repository.settle_call(call_id, usage, cost, content, bool(cache_valid))
        if cost is None:
            raise ProviderError("inference_consumption_unknown")


class PostgresFinOps:
    def __init__(self, dsn):
        self.dsn = dsn

    def cached_reply(self, profile_id, cache_key):
        from hazard_worker.inference import InferenceReply

        with self._connect() as connection:
            row = connection.execute(
                "SELECT response FROM inference_cache WHERE profile_id = %s AND cache_key = %s",
                (profile_id, cache_key)).fetchone()
        if row is None:
            return None
        return InferenceReply(deepcopy(row["response"]),
                              {"prompt_eval_count": 0, "eval_count": 0, "cache_hit": True},
                              row["response"] if isinstance(row["response"], str) else None)

    def load_budget(self, profile_id):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT currency, budget_limit, per_call_cap, input_per_million, output_per_million, "
                "rate_card_version FROM inference_budgets WHERE profile_id = %s", (profile_id,)).fetchone()
        if row is None:
            raise ValueError("FinOps budget is not configured for the worker profile")
        return {key: str(row[key]) if isinstance(row[key], Decimal) else row[key] for key in row.keys()}

    def bind_profile(self, profile_id, fingerprint):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT profile_fingerprint FROM inference_budgets WHERE profile_id = %s FOR UPDATE",
                (profile_id,)).fetchone()
            if row is None:
                raise ValueError("FinOps budget is not configured for the worker profile")
            stored = row["profile_fingerprint"]
            if stored is None:
                connection.execute(
                    "UPDATE inference_budgets SET profile_fingerprint = %s, updated_at = clock_timestamp() "
                    "WHERE profile_id = %s", (fingerprint, profile_id))
            elif stored != fingerprint:
                raise ValueError("Worker profile fingerprint differs from its database binding")

    def reserve_call(self, profile_id, job_id, attempt_no, cache_key, call_id, fingerprint):
        with self._connect() as connection:
            job = connection.execute(
                "SELECT state, attempt_count, lease_expires_at > clock_timestamp() AS active "
                "FROM jobs WHERE job_id = %s FOR UPDATE", (job_id,)).fetchone()
            if (job is None or job["state"] != "running" or job["attempt_count"] != attempt_no
                    or not job["active"]):
                raise ProviderError("inference_lease_lost")
            budget = connection.execute(
                "SELECT profile_fingerprint, budget_limit, per_call_cap, spent, held, overrun "
                "FROM inference_budgets WHERE profile_id = %s FOR UPDATE", (profile_id,)).fetchone()
            if budget is None or budget["profile_fingerprint"] != fingerprint:
                raise ValueError("Worker profile fingerprint is not bound to this database")
            job = connection.execute(
                "SELECT state, attempt_count, lease_expires_at, "
                "lease_expires_at > clock_timestamp() AS active "
                "FROM jobs WHERE job_id = %s", (job_id,)).fetchone()
            if (job["state"] != "running" or job["attempt_count"] != attempt_no or not job["active"]):
                raise ProviderError("inference_lease_lost")
            cached = connection.execute(
                "SELECT 1 FROM inference_cache WHERE profile_id = %s AND cache_key = %s",
                (profile_id, cache_key)).fetchone()
            if cached:
                raise ProviderError("cache_race_retry", retryable=True)
            previous = connection.execute(
                "SELECT call_id, status, attempt_lease_expires_at > clock_timestamp() AS active "
                "FROM inference_calls WHERE profile_id = %s AND cache_key = %s "
                "AND status IN ('in_flight', 'unknown') ORDER BY created_at DESC LIMIT 1 FOR UPDATE",
                (profile_id, cache_key)).fetchone()
            if previous:
                if previous["status"] == "in_flight" and previous["active"]:
                    raise ProviderError("inference_call_in_progress", retryable=True)
                if previous["status"] == "in_flight":
                    connection.execute(
                        "UPDATE inference_calls SET status = 'unknown' WHERE call_id = %s",
                        (previous["call_id"],))
                    connection.commit()
                raise ProviderError("inference_consumption_unknown")
            cap = budget["per_call_cap"]
            reserved = connection.execute(
                "UPDATE inference_budgets SET held = held + %s, updated_at = clock_timestamp() "
                "WHERE profile_id = %s AND NOT overrun AND spent + held + %s <= budget_limit "
                "RETURNING 1", (cap, profile_id, cap)).fetchone()
            if reserved is None:
                raise ProviderError("budget_exhausted")
            connection.execute(
                "INSERT INTO inference_calls (call_id, profile_id, job_id, attempt_no, "
                "attempt_lease_expires_at, cache_key, status, reservation_cap) "
                "VALUES (%s, %s, %s, %s, %s, %s, 'in_flight', %s)",
                (call_id, profile_id, job_id, attempt_no, job["lease_expires_at"], cache_key, cap))

    def settle_call(self, call_id, usage, cost, response, cache):
        cache_content = response if cache else None
        with self._connect() as connection:
            settled = connection.execute(
                "SELECT settle_inference_call(%s, %s, %s, %s, %s) AS settled",
                (call_id, Jsonb(usage) if usage is not None else None, cost,
                 Jsonb(cache_content) if cache_content is not None else None, cache)).fetchone()["settled"]
        if not settled:
            raise ProviderError("inference_lease_lost")

    def mark_call_unknown(self, call_id):
        with self._connect() as connection:
            call = connection.execute(
                "SELECT job_id, profile_id FROM inference_calls WHERE call_id = %s", (call_id,)).fetchone()
            if call is None:
                return
            connection.execute("SELECT job_id FROM jobs WHERE job_id = %s FOR UPDATE", (call["job_id"],))
            connection.execute("SELECT profile_id FROM inference_budgets WHERE profile_id = %s FOR UPDATE",
                               (call["profile_id"],))
            connection.execute(
                "UPDATE inference_calls SET status = 'unknown' WHERE call_id = %s AND status = 'in_flight'",
                (call_id,))

    def sweep_expired(self):
        with self._connect() as connection:
            return connection.execute(
                "SELECT mark_expired_inference_calls() AS updated").fetchone()["updated"]

    def _connect(self):
        import psycopg
        from psycopg.rows import dict_row

        return psycopg.connect(self.dsn, row_factory=dict_row)


def no_op(stage):
    return None
