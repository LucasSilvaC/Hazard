BEGIN;

SELECT pg_advisory_xact_lock(hashtext('hazard:infra/database/006_ollama_qwen3_4b_rag_profile.sql'));

INSERT INTO analysis_profiles (profile_id, max_attempts, lease_seconds, retry_delay_seconds)
VALUES ('ollama-qwen3-4b-rag.v1', 3, 3600, 1)
ON CONFLICT (profile_id) DO NOTHING;

INSERT INTO inference_budgets (
    profile_id, currency, budget_limit, per_call_cap, input_per_million, output_per_million, rate_card_version
)
VALUES ('ollama-qwen3-4b-rag.v1', 'USD', 0, 0, 0, 0, 'ollama-local-api-zero.v1')
ON CONFLICT (profile_id) DO NOTHING;

COMMIT;
