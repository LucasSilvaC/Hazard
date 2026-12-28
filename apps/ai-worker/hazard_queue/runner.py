import time
from os import environ

from hazard_worker.provider import ProviderError

from hazard_queue.engine import build_engine_factory
from hazard_queue.finops import PostgresFinOps
from hazard_queue.repository import QueueRepository


def no_op(stage):
    return None


class QueueRunner:
    def __init__(self, dsn, profile_id, engine_factory, failpoint=None):
        self.repository = QueueRepository(dsn)
        self.finops = PostgresFinOps(dsn)
        self.profile_id = profile_id
        self.failpoint = failpoint or no_op
        self.engine_factory = engine_factory

    def run_once(self):
        self.finops.sweep_expired()
        job = self.repository.claim(self.profile_id)
        if job is None:
            return False
        payload = job["payload"]
        if not valid_job_envelope(payload, str(job["job_id"]), self.profile_id):
            self.repository.finish(job["job_id"], job["attempt_no"], error="invalid_job_envelope",
                                   retryable=False)
            return True
        try:
            engine = self.engine_factory(job["job_id"], job["attempt_no"])
            result = engine.run(payload["input"])
        except ProviderError as error:
            self.repository.finish(job["job_id"], job["attempt_no"], error=error.code,
                                   retryable=error.retryable)
            return True
        except Exception:
            self.repository.finish(job["job_id"], job["attempt_no"], error="worker_execution_error",
                                   retryable=False)
            return True
        if result.status in {"completed", "review_required"}:
            self.failpoint("after_cache_confirmation_before_finish")
            self.repository.finish(job["job_id"], job["attempt_no"], result.model_dump(mode="json"))
            return True
        error = result.errors[-1] if result.errors else {}
        self.repository.finish(job["job_id"], job["attempt_no"], error=error.get("code", "worker_execution_error"),
                               retryable=bool(error.get("retryable", False)))
        return True

    def run_forever(self, poll_interval=1.0):
        while True:
            if not self.run_once():
                time.sleep(poll_interval)


def build_runner(dsn=None, profile_id=None, failpoint=None, before_provider_call=None):
    resolved_dsn = dsn or environ.get("HAZARD_DATABASE_URL")
    if not resolved_dsn:
        raise ValueError("HAZARD_DATABASE_URL is required")
    resolved_profile = profile_id or environ.get("HAZARD_WORKER_PROFILE", "deterministic.v1")
    resolved_failpoint = failpoint or no_op
    engine_factory = build_engine_factory(resolved_dsn, resolved_profile, resolved_failpoint,
                                          before_provider_call)
    return QueueRunner(resolved_dsn, resolved_profile, engine_factory, resolved_failpoint)


def valid_job_envelope(payload, job_id, profile_id):
    return (isinstance(payload, dict)
            and set(payload) == {"schema_version", "job_id", "profile_id", "input"}
            and payload["schema_version"] == "analysis-job.v1"
            and payload["job_id"] == job_id
            and payload["profile_id"] == profile_id
            and isinstance(payload["input"], dict))
