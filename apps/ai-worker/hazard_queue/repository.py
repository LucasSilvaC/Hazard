from psycopg.types.json import Jsonb


class QueueRepository:
    def __init__(self, dsn):
        self.dsn = dsn

    def claim(self, profile_id):
        with self._connect() as connection:
            return connection.execute(
                "SELECT job_id, attempt_no, lease_expires_at, payload FROM claim_job(%s)",
                (profile_id,)).fetchone()

    def finish(self, job_id, attempt_no, result=None, error=None, retryable=None):
        with self._connect() as connection:
            return connection.execute(
                "SELECT finish_job(%s, %s, %s, %s, %s) AS finished",
                (job_id, attempt_no, Jsonb(result) if result is not None else None,
                 error, retryable)).fetchone()["finished"]

    def profile(self, profile_id):
        with self._connect() as connection:
            return connection.execute(
                "SELECT max_attempts, lease_seconds, retry_delay_seconds "
                "FROM analysis_profiles WHERE profile_id = %s", (profile_id,)).fetchone()

    def _connect(self):
        import psycopg
        from psycopg.rows import dict_row

        return psycopg.connect(self.dsn, row_factory=dict_row)
