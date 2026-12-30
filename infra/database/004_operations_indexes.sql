BEGIN;

SELECT pg_advisory_xact_lock(hashtext('hazard:infra/database/004_operations_indexes.sql'));

CREATE INDEX IF NOT EXISTS jobs_created_at_idx
    ON jobs (created_at DESC, job_id);

CREATE INDEX IF NOT EXISTS jobs_profile_state_idx
    ON jobs (profile_id, state);

CREATE INDEX IF NOT EXISTS human_reviews_created_at_idx
    ON human_reviews (created_at DESC, review_id);

CREATE INDEX IF NOT EXISTS inference_calls_profile_status_idx
    ON inference_calls (profile_id, status);

COMMIT;
