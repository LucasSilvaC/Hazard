import { HumanReview, PublishedAnalysisDetail } from './analysis';
import { JobState, PublishedAnalysisStatus, ReviewDecision } from './taxonomy';

export interface AnalysisInput {
  readonly schema_version?: 'analysis-input.v1';
  readonly report_id: string;
  readonly group_id: string;
  readonly narrative_version: string;
  readonly narrative_sha256: string;
  readonly narrative: string;
}

export interface ASRSImportRequest {
  readonly acn: string;
  readonly source_revision: string;
  readonly input: AnalysisInput;
}

export interface NarrativeVersionResponse {
  readonly report_id: string;
  readonly narrative_version: string;
  readonly narrative_sha256: string;
}

export interface ScheduleAnalysisRequest {
  readonly narrative_version: string;
  readonly profile_id: string;
}

export interface AnalysisProfile {
  readonly profile_id: string;
  readonly max_attempts: number;
  readonly lease_seconds: number;
  readonly retry_delay_seconds: number;
}

export interface Job {
  readonly job_id: string;
  readonly report_id: string;
  readonly narrative_version: string;
  readonly profile_id: string;
  readonly state: JobState;
  readonly attempt_count: number;
  readonly max_attempts: number;
  readonly created_at: string;
  readonly updated_at: string;
  readonly available_at: string;
  readonly lease_expires_at: string | null;
  readonly last_error: string | null;
  readonly analysis_version: string | null;
}

export interface NarrativeDetail {
  readonly report_id: string;
  readonly narrative_version: string;
  readonly source_revision: string;
  readonly group_id: string;
  readonly narrative_sha256: string;
  readonly narrative: string;
}

export interface IncidentSummary {
  readonly report_id: string;
  readonly acn: string;
  readonly narrative_count: number;
  readonly latest_narrative_version: string;
  readonly latest_job_id: string | null;
  readonly latest_job_state: JobState | null;
  readonly latest_profile_id: string | null;
  readonly latest_analysis_version: string | null;
  readonly latest_analysis_status: PublishedAnalysisStatus | null;
  readonly latest_classification_label: string | null;
  readonly review_count: number;
  readonly latest_review_decision: ReviewDecision | null;
  readonly updated_at: string | null;
}

export interface IncidentListResponse {
  readonly items: readonly IncidentSummary[];
  readonly total: number;
}

export type IncidentAnalysisStatusFilter = PublishedAnalysisStatus | 'none';

export type IncidentReviewStateFilter = 'pending' | 'reviewed' | 'all';

export interface IncidentListFilters {
  readonly q?: string;
  readonly job_state?: JobState;
  readonly analysis_status?: IncidentAnalysisStatusFilter;
  readonly review_state?: IncidentReviewStateFilter;
  readonly limit?: number;
}

export interface IncidentDetail {
  readonly report_id: string;
  readonly acn: string;
  readonly narratives: readonly NarrativeDetail[];
  readonly jobs: readonly Job[];
  readonly analyses: readonly PublishedAnalysisDetail[];
}

export type ReviewQueueStatusFilter = 'pending' | 'reviewed' | 'all';

export interface ReviewQueueItem {
  readonly report_id: string;
  readonly acn: string;
  readonly narrative_version: string;
  readonly profile_id: string;
  readonly job_id: string;
  readonly analysis_version: string;
  readonly analysis_status: PublishedAnalysisStatus;
  readonly classification_label: string | null;
  readonly review_reasons: readonly string[];
  readonly narrative_excerpt: string;
  readonly created_at: string;
  readonly review_count: number;
  readonly latest_review: HumanReview | null;
}

export interface ReviewQueueListResponse {
  readonly items: readonly ReviewQueueItem[];
  readonly total: number;
}

export interface HealthResponse {
  readonly status: 'ok';
}

export interface ApiErrorEnvelope {
  readonly error: string;
}
