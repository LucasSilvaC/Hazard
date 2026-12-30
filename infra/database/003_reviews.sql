BEGIN;

SELECT pg_advisory_xact_lock(hashtext('hazard:infra/database/003_reviews.sql'));

CREATE TABLE IF NOT EXISTS human_reviews (
    review_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_version uuid NOT NULL REFERENCES analyses(analysis_version),
    decision text NOT NULL CHECK (decision IN ('approved', 'corrected', 'rejected')),
    corrected_label text CHECK (
        corrected_label IS NULL OR corrected_label IN (
            'Human Factors',
            'Aircraft',
            'Procedure',
            'Company Policy',
            'Documentation',
            'Parts and Tools',
            'Other Operations'
        )
    ),
    justification text NOT NULL CHECK (length(btrim(justification)) > 0),
    reviewer_id text NOT NULL CHECK (length(btrim(reviewer_id)) > 0),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK ((decision = 'corrected') = (corrected_label IS NOT NULL))
);

CREATE OR REPLACE TRIGGER human_reviews_immutable
    BEFORE UPDATE ON human_reviews FOR EACH ROW EXECUTE FUNCTION reject_immutable_update();

CREATE INDEX IF NOT EXISTS human_reviews_analysis_created_idx
    ON human_reviews (analysis_version, created_at DESC, review_id);

CREATE INDEX IF NOT EXISTS jobs_report_created_idx
    ON jobs (report_id, created_at DESC, job_id);

CREATE INDEX IF NOT EXISTS analyses_created_idx
    ON analyses (created_at DESC, analysis_version);

COMMIT;
