import { TaxonomyLabel } from './taxonomy';

export const OVERVIEW_WINDOW_OPTIONS = [7, 30, 90] as const;

export type OverviewWindowDays = (typeof OVERVIEW_WINDOW_OPTIONS)[number];

export interface OverviewTotals {
  readonly total_reports: number;
  readonly total_narratives: number;
  readonly total_analyses: number;
  readonly completed_analyses: number;
  readonly review_required_analyses: number;
  readonly pending_review_count: number;
  readonly reviewed_analyses_count: number;
  readonly active_jobs_count: number;
  readonly failed_jobs_count: number;
}

export interface TaxonomyDistributionItem {
  readonly label: TaxonomyLabel;
  readonly engine_count: number;
  readonly human_corrected_count: number;
}

export interface ReviewDecisionCounts {
  readonly approved: number;
  readonly corrected: number;
  readonly rejected: number;
}

export interface DailySeriesPoint {
  readonly date: string;
  readonly jobs_created: number;
  readonly completed_analyses: number;
  readonly review_required_analyses: number;
  readonly human_reviews: number;
}

export interface OverviewResponse {
  readonly window_days: number;
  readonly totals: OverviewTotals;
  readonly taxonomy_distribution: readonly TaxonomyDistributionItem[];
  readonly review_decisions: ReviewDecisionCounts;
  readonly daily_series: readonly DailySeriesPoint[];
}

export interface ProfileBudgetSummary {
  readonly profile_id: string;
  readonly currency: string;
  readonly budget_limit: number;
  readonly per_call_cap: number;
  readonly spent: number;
  readonly held: number;
  readonly remaining: number;
  readonly overrun: boolean;
  readonly rate_card_version: string;
  readonly profile_fingerprint: string | null;
  readonly updated_at: string;
}

export interface InferenceSummary {
  readonly currency: string | null;
  readonly settled_calls: number;
  readonly in_flight_calls: number;
  readonly unknown_calls: number;
  readonly total_calls: number;
  readonly total_spent: number;
  readonly total_held: number;
  readonly cache_entries: number;
  readonly completed_analyses: number;
  readonly cost_per_completed_analysis: number | null;
}

export interface JobStateCounts {
  readonly queued: number;
  readonly running: number;
  readonly succeeded: number;
  readonly failed: number;
}

export const ATTEMPT_OUTCOMES = [
  'completed',
  'review_required',
  'retryable_error',
  'terminal_error',
  'lease_expired',
] as const;

export type AttemptOutcome = (typeof ATTEMPT_OUTCOMES)[number];

export interface AttemptOutcomeCounts {
  readonly completed: number;
  readonly review_required: number;
  readonly retryable_error: number;
  readonly terminal_error: number;
  readonly lease_expired: number;
}

export interface TopErrorItem {
  readonly error_code: string;
  readonly count: number;
}

export interface JobReliability {
  readonly total_jobs: number;
  readonly total_attempts: number;
  readonly retried_jobs: number;
  readonly retry_rate: number;
  readonly states: JobStateCounts;
  readonly outcomes: AttemptOutcomeCounts;
  readonly top_errors: readonly TopErrorItem[];
}

export interface EngineVersionUsage {
  readonly profile_id: string;
  readonly graph_version: string;
  readonly prompt_version: string;
  readonly completed_count: number;
  readonly review_required_count: number;
  readonly total_count: number;
}

export interface AiOperationsResponse {
  readonly profile_id: string | null;
  readonly available_profiles: readonly string[];
  readonly budgets: readonly ProfileBudgetSummary[];
  readonly inference_summary: InferenceSummary;
  readonly job_reliability: JobReliability;
  readonly engine_versions: readonly EngineVersionUsage[];
}
