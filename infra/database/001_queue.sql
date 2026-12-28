BEGIN;

-- Serialize this local migration and make re-running it safe.
SELECT pg_advisory_xact_lock(hashtext('hazard:infra/database/001_queue.sql'));

CREATE TABLE IF NOT EXISTS reports (
    report_id text PRIMARY KEY,
    acn text NOT NULL UNIQUE CHECK (acn ~ '^[0-9]+$')
);

CREATE TABLE IF NOT EXISTS narratives (
    report_id text NOT NULL REFERENCES reports(report_id),
    narrative_version text NOT NULL,
    source_revision text NOT NULL,
    group_id text NOT NULL,
    narrative_sha256 text NOT NULL CHECK (narrative_sha256 ~ '^[0-9a-f]{64}$'),
    narrative text NOT NULL CHECK (length(btrim(narrative)) > 0),
    PRIMARY KEY (report_id, narrative_version)
);

CREATE TABLE IF NOT EXISTS analysis_profiles (
    profile_id text PRIMARY KEY,
    max_attempts integer NOT NULL CHECK (max_attempts > 0),
    lease_seconds integer NOT NULL CHECK (lease_seconds > 0),
    retry_delay_seconds integer NOT NULL CHECK (retry_delay_seconds >= 0)
);

INSERT INTO analysis_profiles (profile_id, max_attempts, lease_seconds, retry_delay_seconds)
VALUES ('deterministic.v1', 3, 30, 1)
ON CONFLICT (profile_id) DO NOTHING;

CREATE TABLE IF NOT EXISTS jobs (
    job_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id text NOT NULL,
    narrative_version text NOT NULL,
    profile_id text NOT NULL REFERENCES analysis_profiles(profile_id),
    state text NOT NULL DEFAULT 'queued'
        CHECK (state IN ('queued', 'running', 'succeeded', 'failed')),
    attempt_count integer NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
    lease_expires_at timestamptz,
    available_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    last_error text,
    analysis_version uuid,
    FOREIGN KEY (report_id, narrative_version)
        REFERENCES narratives(report_id, narrative_version),
    UNIQUE (report_id, narrative_version, profile_id),
    CHECK ((state = 'running') = (lease_expires_at IS NOT NULL)),
    CHECK ((state = 'succeeded') = (analysis_version IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS job_attempts (
    job_id uuid NOT NULL REFERENCES jobs(job_id),
    attempt_no integer NOT NULL CHECK (attempt_no > 0),
    started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    lease_expires_at timestamptz NOT NULL,
    finished_at timestamptz,
    outcome text CHECK (outcome IN (
        'completed', 'review_required', 'retryable_error', 'terminal_error', 'lease_expired'
    )),
    error text,
    retryable boolean,
    execution_id uuid,
    PRIMARY KEY (job_id, attempt_no),
    CHECK ((finished_at IS NULL) = (outcome IS NULL))
);

CREATE TABLE IF NOT EXISTS analyses (
    analysis_version uuid PRIMARY KEY,
    job_id uuid NOT NULL UNIQUE REFERENCES jobs(job_id),
    result jsonb NOT NULL CHECK (jsonb_typeof(result) = 'object'),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE UNIQUE INDEX IF NOT EXISTS analyses_job_version_idx
    ON analyses (job_id, analysis_version);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'jobs'::regclass AND conname = 'jobs_published_analysis_fkey'
    ) THEN
        ALTER TABLE jobs
            ADD CONSTRAINT jobs_published_analysis_fkey
            FOREIGN KEY (job_id, analysis_version) REFERENCES analyses(job_id, analysis_version);
    END IF;
END;
$$;

CREATE OR REPLACE FUNCTION reject_immutable_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'rows in % are immutable', TG_TABLE_NAME USING ERRCODE = '55000';
END;
$$;

CREATE OR REPLACE TRIGGER reports_immutable
    BEFORE UPDATE ON reports FOR EACH ROW EXECUTE FUNCTION reject_immutable_update();
CREATE OR REPLACE TRIGGER narratives_immutable
    BEFORE UPDATE ON narratives FOR EACH ROW EXECUTE FUNCTION reject_immutable_update();
CREATE OR REPLACE TRIGGER analysis_profiles_immutable
    BEFORE UPDATE ON analysis_profiles FOR EACH ROW EXECUTE FUNCTION reject_immutable_update();
CREATE OR REPLACE TRIGGER analyses_immutable
    BEFORE UPDATE ON analyses FOR EACH ROW EXECUTE FUNCTION reject_immutable_update();

CREATE INDEX IF NOT EXISTS jobs_due_idx
    ON jobs (profile_id, available_at, created_at, job_id)
    WHERE state = 'queued';
CREATE INDEX IF NOT EXISTS jobs_expired_lease_idx
    ON jobs (profile_id, lease_expires_at, created_at, job_id)
    WHERE state = 'running';

CREATE OR REPLACE FUNCTION claim_job(p_profile_id text)
RETURNS TABLE (job_id uuid, attempt_no integer, lease_expires_at timestamptz, payload jsonb)
LANGUAGE plpgsql
AS $$
DECLARE
    v_now timestamptz := clock_timestamp();
    v_job_id uuid;
    v_old_attempt integer;
    v_old_state text;
    v_attempt integer;
    v_lease_expires_at timestamptz;
    v_max_attempts integer;
    v_lease_seconds integer;
BEGIN
    SELECT p.max_attempts, p.lease_seconds
      INTO v_max_attempts, v_lease_seconds
      FROM analysis_profiles AS p
     WHERE p.profile_id = p_profile_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'unknown analysis profile: %', p_profile_id USING ERRCODE = '22023';
    END IF;

    -- Expired jobs which used their final attempt become terminal atomically.
    WITH expired AS (
        SELECT j.job_id
          FROM jobs AS j
         WHERE j.profile_id = p_profile_id
           AND j.state = 'running'
           AND j.lease_expires_at <= v_now
           AND j.attempt_count >= v_max_attempts
         ORDER BY j.lease_expires_at, j.job_id
         FOR UPDATE OF j SKIP LOCKED
         LIMIT 64
    ), exhausted AS (
        UPDATE jobs AS j
           SET state = 'failed', lease_expires_at = NULL,
               last_error = 'lease_expired_max_attempts', updated_at = v_now
          FROM expired AS e
         WHERE j.job_id = e.job_id
        RETURNING j.job_id, j.attempt_count
    )
    UPDATE job_attempts AS a
       SET finished_at = v_now, outcome = 'lease_expired',
           error = 'lease_expired_max_attempts', retryable = true
      FROM exhausted AS e
     WHERE a.job_id = e.job_id
       AND a.attempt_no = e.attempt_count
       AND a.finished_at IS NULL;

    SELECT j.job_id, j.attempt_count, j.state
      INTO v_job_id, v_old_attempt, v_old_state
      FROM jobs AS j
     WHERE j.profile_id = p_profile_id
       AND j.attempt_count < v_max_attempts
       AND ((j.state = 'queued' AND j.available_at <= v_now)
         OR (j.state = 'running' AND j.lease_expires_at <= v_now))
     ORDER BY j.available_at, j.created_at, j.job_id
     FOR UPDATE OF j SKIP LOCKED
     LIMIT 1;
    IF NOT FOUND THEN
        RETURN;
    END IF;

    v_now := clock_timestamp();
    IF v_old_state = 'running' THEN
        UPDATE job_attempts AS a
           SET finished_at = v_now, outcome = 'lease_expired',
               error = 'lease_expired', retryable = true
         WHERE a.job_id = v_job_id
           AND a.attempt_no = v_old_attempt
           AND a.finished_at IS NULL;
    END IF;

    v_attempt := v_old_attempt + 1;
    v_lease_expires_at := v_now + make_interval(secs => v_lease_seconds);
    UPDATE jobs AS j
       SET state = 'running', attempt_count = v_attempt,
           lease_expires_at = v_lease_expires_at, updated_at = v_now,
           last_error = CASE WHEN v_old_state = 'running' THEN 'lease_expired' ELSE j.last_error END
     WHERE j.job_id = v_job_id;

    INSERT INTO job_attempts (job_id, attempt_no, started_at, lease_expires_at)
    VALUES (v_job_id, v_attempt, v_now, v_lease_expires_at);

    RETURN QUERY
    SELECT j.job_id, j.attempt_count, j.lease_expires_at,
           jsonb_build_object(
               'schema_version', 'analysis-job.v1',
               'job_id', j.job_id,
               'profile_id', j.profile_id,
               'input', jsonb_build_object(
                   'schema_version', 'analysis-input.v1',
                   'report_id', n.report_id,
                   'group_id', n.group_id,
                   'narrative_version', n.narrative_version,
                   'narrative_sha256', n.narrative_sha256,
                   'narrative', n.narrative
               )
           )
      FROM jobs AS j
      JOIN narratives AS n
        ON n.report_id = j.report_id AND n.narrative_version = j.narrative_version
     WHERE j.job_id = v_job_id;
END;
$$;

CREATE OR REPLACE FUNCTION finish_job(
    p_job_id uuid,
    p_attempt_no integer,
    p_result jsonb,
    p_error text,
    p_retryable boolean
)
RETURNS boolean
LANGUAGE plpgsql
AS $$
DECLARE
    v_job jobs%ROWTYPE;
    v_narrative narratives%ROWTYPE;
    v_profile analysis_profiles%ROWTYPE;
    v_now timestamptz;
    v_execution_id uuid;
    v_status text;
    v_outcome text;
    v_rows integer;
BEGIN
    SELECT j.* INTO v_job
      FROM jobs AS j
     WHERE j.job_id = p_job_id
     FOR UPDATE;
    IF NOT FOUND THEN
        RETURN false;
    END IF;

    -- This check fences stale workers even before another claimant reclaims the row.
    v_now := clock_timestamp();
    IF v_job.state <> 'running'
       OR v_job.attempt_count IS DISTINCT FROM p_attempt_no
       OR v_job.lease_expires_at IS NULL
       OR v_job.lease_expires_at <= v_now THEN
        RETURN false;
    END IF;

    SELECT p.* INTO v_profile
      FROM analysis_profiles AS p
     WHERE p.profile_id = v_job.profile_id;
    SELECT n.* INTO v_narrative
      FROM narratives AS n
     WHERE n.report_id = v_job.report_id
       AND n.narrative_version = v_job.narrative_version;

    IF p_result IS NOT NULL THEN
        IF p_error IS NOT NULL OR p_retryable IS NOT NULL THEN
            RAISE EXCEPTION 'result and error fields cannot be combined' USING ERRCODE = '22023';
        END IF;
        v_status := p_result ->> 'status';
        IF p_result ->> 'schema_version' IS DISTINCT FROM 'analysis-result.v1'
           OR v_status IS NULL OR v_status NOT IN ('completed', 'review_required')
           OR jsonb_typeof(p_result -> 'input') IS DISTINCT FROM 'object'
           OR p_result #>> '{input,report_id}' IS DISTINCT FROM v_narrative.report_id
           OR p_result #>> '{input,group_id}' IS DISTINCT FROM v_narrative.group_id
           OR p_result #>> '{input,narrative_version}' IS DISTINCT FROM v_narrative.narrative_version
           OR p_result #>> '{input,narrative_sha256}' IS DISTINCT FROM v_narrative.narrative_sha256
           OR jsonb_typeof(p_result -> 'published') IS DISTINCT FROM
              (CASE WHEN v_status = 'completed' THEN 'object' ELSE 'null' END)
           OR coalesce(p_result ->> 'execution_id', '') = '' THEN
            RAISE EXCEPTION 'analysis result does not match the leased narrative or result contract' USING ERRCODE = '22023';
        END IF;
        BEGIN
            v_execution_id := (p_result ->> 'execution_id')::uuid;
        EXCEPTION WHEN invalid_text_representation THEN
            RAISE EXCEPTION 'execution_id must be a UUID' USING ERRCODE = '22023';
        END;

        UPDATE job_attempts AS a
           SET finished_at = v_now, outcome = v_status,
               execution_id = v_execution_id
         WHERE a.job_id = p_job_id AND a.attempt_no = p_attempt_no
           AND a.finished_at IS NULL;
        GET DIAGNOSTICS v_rows = ROW_COUNT;
        IF v_rows <> 1 THEN
            RETURN false;
        END IF;

        INSERT INTO analyses (analysis_version, job_id, result)
        VALUES (v_execution_id, p_job_id, p_result);
        UPDATE jobs AS j
           SET state = 'succeeded', lease_expires_at = NULL,
               analysis_version = v_execution_id, updated_at = v_now, last_error = NULL
         WHERE j.job_id = p_job_id;
        RETURN true;
    END IF;

    IF p_error IS NULL OR p_retryable IS NULL THEN
        RAISE EXCEPTION 'an error and retryable flag are required when no result is supplied' USING ERRCODE = '22023';
    END IF;
    v_outcome := CASE WHEN p_retryable THEN 'retryable_error' ELSE 'terminal_error' END;
    UPDATE job_attempts AS a
       SET finished_at = v_now, outcome = v_outcome,
           error = p_error, retryable = p_retryable
     WHERE a.job_id = p_job_id AND a.attempt_no = p_attempt_no
       AND a.finished_at IS NULL;
    GET DIAGNOSTICS v_rows = ROW_COUNT;
    IF v_rows <> 1 THEN
        RETURN false;
    END IF;

    IF p_retryable AND p_attempt_no < v_profile.max_attempts THEN
        UPDATE jobs AS j
           SET state = 'queued', lease_expires_at = NULL,
               available_at = v_now + make_interval(secs => v_profile.retry_delay_seconds),
               updated_at = v_now, last_error = p_error
         WHERE j.job_id = p_job_id;
    ELSE
        UPDATE jobs AS j
           SET state = 'failed', lease_expires_at = NULL,
               updated_at = v_now, last_error = p_error
         WHERE j.job_id = p_job_id;
    END IF;
    RETURN true;
END;
$$;

COMMIT;
