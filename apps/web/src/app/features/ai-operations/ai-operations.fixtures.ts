import { AiOperationsResponse } from '../../core/contracts';

export function emptyOperations(): AiOperationsResponse {
  return {
    profile_id: null,
    available_profiles: ['deterministic.v1', 'other.v1'],
    budgets: [],
    inference_summary: {
      currency: null,
      settled_calls: 0,
      in_flight_calls: 0,
      unknown_calls: 0,
      total_calls: 0,
      total_spent: 0,
      total_held: 0,
      cache_entries: 0,
      completed_analyses: 0,
      cost_per_completed_analysis: null,
    },
    job_reliability: {
      total_jobs: 0,
      total_attempts: 0,
      retried_jobs: 0,
      retry_rate: 0,
      states: { queued: 0, running: 0, succeeded: 0, failed: 0 },
      outcomes: {
        completed: 0,
        review_required: 0,
        retryable_error: 0,
        terminal_error: 0,
        lease_expired: 0,
      },
      top_errors: [],
    },
    engine_versions: [],
  };
}

export function populatedOperations(): AiOperationsResponse {
  const empty = emptyOperations();
  return {
    ...empty,
    budgets: [
      {
        profile_id: 'deterministic.v1',
        currency: 'USD',
        budget_limit: 10,
        per_call_cap: 1,
        spent: 4,
        held: 2,
        remaining: 4,
        overrun: false,
        rate_card_version: 'prices.v1',
        profile_fingerprint: null,
        updated_at: '2026-12-29T12:00:00Z',
      },
    ],
    inference_summary: {
      currency: 'USD',
      settled_calls: 4,
      in_flight_calls: 1,
      unknown_calls: 1,
      total_calls: 6,
      total_spent: 4,
      total_held: 2,
      cache_entries: 3,
      completed_analyses: 2,
      cost_per_completed_analysis: 2,
    },
    job_reliability: {
      total_jobs: 4,
      total_attempts: 5,
      retried_jobs: 1,
      retry_rate: 0.25,
      states: { queued: 1, running: 0, succeeded: 2, failed: 1 },
      outcomes: {
        completed: 2,
        review_required: 1,
        retryable_error: 1,
        terminal_error: 1,
        lease_expired: 0,
      },
      top_errors: [{ error_code: 'provider_timeout', count: 1 }],
    },
    engine_versions: [
      {
        profile_id: 'deterministic.v1',
        graph_version: 'graph.v1',
        prompt_version: 'prompt.v2',
        completed_count: 2,
        review_required_count: 1,
        total_count: 3,
      },
    ],
  };
}
