BEGIN;

SELECT pg_advisory_xact_lock(hashtext('hazard:infra/database/002_finops.sql'));

CREATE TABLE IF NOT EXISTS inference_budgets (
    profile_id text PRIMARY KEY REFERENCES analysis_profiles(profile_id),
    profile_fingerprint text CHECK (profile_fingerprint IS NULL OR profile_fingerprint ~ '^[0-9a-f]{64}$'),
    currency char(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
    budget_limit numeric NOT NULL CHECK (budget_limit >= 0),
    per_call_cap numeric NOT NULL CHECK (per_call_cap >= 0),
    input_per_million numeric NOT NULL CHECK (input_per_million >= 0),
    output_per_million numeric NOT NULL CHECK (output_per_million >= 0),
    rate_card_version text NOT NULL CHECK (length(btrim(rate_card_version)) > 0),
    spent numeric NOT NULL DEFAULT 0 CHECK (spent >= 0),
    held numeric NOT NULL DEFAULT 0 CHECK (held >= 0),
    overrun boolean NOT NULL DEFAULT false,
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK (per_call_cap > 0 OR (input_per_million = 0 AND output_per_million = 0))
);

CREATE TABLE IF NOT EXISTS inference_calls (
    call_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id text NOT NULL REFERENCES inference_budgets(profile_id),
    job_id uuid NOT NULL,
    attempt_no integer NOT NULL,
    attempt_lease_expires_at timestamptz NOT NULL,
    cache_key text NOT NULL CHECK (cache_key ~ '^[0-9a-f]{64}$'),
    status text NOT NULL CHECK (status IN ('in_flight', 'settled', 'unknown')),
    reservation_cap numeric NOT NULL CHECK (reservation_cap >= 0),
    actual_cost numeric CHECK (actual_cost >= 0),
    usage jsonb,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    settled_at timestamptz,
    FOREIGN KEY (job_id, attempt_no) REFERENCES job_attempts(job_id, attempt_no),
    CHECK ((status = 'settled') = (settled_at IS NOT NULL)),
    CHECK (status <> 'settled' OR actual_cost IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS inference_cache (
    profile_id text NOT NULL REFERENCES inference_budgets(profile_id),
    cache_key text NOT NULL CHECK (cache_key ~ '^[0-9a-f]{64}$'),
    call_id uuid NOT NULL REFERENCES inference_calls(call_id),
    response jsonb NOT NULL CHECK (jsonb_typeof(response) IN ('object', 'array', 'string')),
    usage jsonb NOT NULL CHECK (jsonb_typeof(usage) = 'object'),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (profile_id, cache_key)
);

CREATE INDEX IF NOT EXISTS inference_calls_cache_status_idx
    ON inference_calls (profile_id, cache_key, created_at DESC)
    WHERE status IN ('in_flight', 'unknown');
CREATE INDEX IF NOT EXISTS inference_calls_expired_attempt_idx
    ON inference_calls (created_at)
    WHERE status = 'in_flight';

INSERT INTO inference_budgets (
    profile_id, profile_fingerprint, currency, budget_limit, per_call_cap,
    input_per_million, output_per_million, rate_card_version
)
VALUES (
    'deterministic.v1',
    NULL,
    'USD', 1.00, 0.01, 10, 20, 'synthetic.v1'
)
ON CONFLICT (profile_id) DO NOTHING;

CREATE OR REPLACE FUNCTION settle_inference_call(
    p_call_id uuid,
    p_usage jsonb,
    p_cost numeric,
    p_response jsonb,
    p_cache boolean
)
RETURNS boolean
LANGUAGE plpgsql
AS $$
DECLARE
    v_call inference_calls%ROWTYPE;
    v_job jobs%ROWTYPE;
BEGIN
    SELECT j.* INTO v_job
      FROM jobs AS j
     WHERE j.job_id = (SELECT c.job_id FROM inference_calls AS c WHERE c.call_id = p_call_id)
     FOR UPDATE;
    IF NOT FOUND OR v_job.state <> 'running'
       OR v_job.attempt_count <> (SELECT c.attempt_no FROM inference_calls AS c WHERE c.call_id = p_call_id)
       OR v_job.lease_expires_at IS NULL OR v_job.lease_expires_at <= clock_timestamp() THEN
        UPDATE inference_calls AS c SET status = 'unknown'
         WHERE c.call_id = p_call_id AND c.status = 'in_flight';
        RETURN false;
    END IF;

    PERFORM 1
      FROM inference_budgets AS b
      JOIN inference_calls AS c ON c.profile_id = b.profile_id
     WHERE c.call_id = p_call_id
     FOR UPDATE OF b;
    SELECT c.* INTO v_call
      FROM inference_calls AS c
     WHERE c.call_id = p_call_id
     FOR UPDATE;
    IF NOT FOUND OR v_call.status = 'settled' THEN
        RETURN false;
    END IF;
    IF v_job.state <> 'running' OR v_job.attempt_count <> v_call.attempt_no
       OR v_job.lease_expires_at IS NULL OR v_job.lease_expires_at <= clock_timestamp() THEN
        UPDATE inference_calls AS c SET status = 'unknown'
         WHERE c.call_id = p_call_id AND c.status = 'in_flight';
        RETURN false;
    END IF;

    IF p_cost IS NOT NULL THEN
        UPDATE inference_budgets AS b
           SET held = b.held - v_call.reservation_cap,
               spent = b.spent + p_cost,
               overrun = b.overrun OR p_cost > v_call.reservation_cap,
               updated_at = clock_timestamp()
         WHERE b.profile_id = v_call.profile_id;
    END IF;

    UPDATE inference_calls AS c
       SET status = CASE WHEN p_cost IS NULL THEN 'unknown' ELSE 'settled' END,
           actual_cost = p_cost,
           usage = p_usage,
           settled_at = CASE WHEN p_cost IS NULL THEN NULL ELSE clock_timestamp() END
     WHERE c.call_id = p_call_id;

    IF p_cache AND p_response IS NOT NULL THEN
        INSERT INTO inference_cache (profile_id, cache_key, call_id, response, usage)
        VALUES (v_call.profile_id, v_call.cache_key, p_call_id, p_response, coalesce(p_usage, '{}'::jsonb))
        ON CONFLICT (profile_id, cache_key) DO NOTHING;
    END IF;
    RETURN true;
END;
$$;

CREATE OR REPLACE FUNCTION mark_expired_inference_calls()
RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    v_count integer;
    v_rows integer;
    v_job_id uuid;
BEGIN
    v_count := 0;
    FOR v_job_id IN
        SELECT j.job_id
          FROM jobs AS j
         WHERE EXISTS (
               SELECT 1 FROM job_attempts AS a
               JOIN inference_calls AS c ON c.job_id = a.job_id AND c.attempt_no = a.attempt_no
                WHERE a.job_id = j.job_id AND c.status = 'in_flight'
                  AND (a.finished_at IS NOT NULL OR a.lease_expires_at <= clock_timestamp()
                       OR j.state <> 'running' OR j.attempt_count <> a.attempt_no
                       OR j.lease_expires_at IS NULL OR j.lease_expires_at <= clock_timestamp())
         )
         FOR UPDATE OF j SKIP LOCKED
    LOOP
        UPDATE inference_calls AS c
           SET status = 'unknown'
          FROM job_attempts AS a
         WHERE a.job_id = c.job_id AND a.attempt_no = c.attempt_no
           AND c.job_id = v_job_id AND c.status = 'in_flight'
           AND (a.finished_at IS NOT NULL OR a.lease_expires_at <= clock_timestamp()
                OR EXISTS (SELECT 1 FROM jobs AS j WHERE j.job_id = c.job_id
                           AND (j.state <> 'running' OR j.attempt_count <> a.attempt_no
                                OR j.lease_expires_at IS NULL
                                OR j.lease_expires_at <= clock_timestamp())));
        GET DIAGNOSTICS v_rows = ROW_COUNT;
        v_count := v_count + v_rows;
    END LOOP;
    RETURN v_count;
END;
$$;

COMMIT;
