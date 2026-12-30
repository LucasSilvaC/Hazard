import {
  AnalysisStatus,
  ProposalDisposition,
  ReviewDecision,
  TaxonomyLabel,
} from './taxonomy';

export interface NarrativeReference {
  readonly report_id: string;
  readonly group_id: string;
  readonly narrative_version: string;
  readonly narrative_sha256: string;
}

export interface Evidence {
  readonly quote: string;
  readonly start?: number | null;
  readonly end?: number | null;
}

export interface Classification {
  readonly label: TaxonomyLabel;
  readonly evidence: readonly Evidence[];
}

export interface Factor {
  readonly statement: string;
  readonly evidence: readonly Evidence[];
}

export interface AnalysisProposal {
  readonly schema_version?: 'analysis-proposal.v1';
  readonly report_id: string;
  readonly narrative_version: string;
  readonly narrative_sha256: string;
  readonly disposition: ProposalDisposition;
  readonly classification: Classification | null;
  readonly factors: readonly Factor[];
  readonly uncertainty_reasons: readonly string[];
}

export interface RetrievedCase {
  readonly report_id: string;
  readonly group_id?: string;
  readonly narrative_version?: string;
  readonly narrative_sha256?: string;
  readonly score?: number;
}

export interface RetrievalSummary {
  readonly index?: Readonly<Record<string, unknown>>;
  readonly cases?: readonly RetrievedCase[];
  readonly [key: string]: unknown;
}

export interface AnalysisResult {
  readonly schema_version?: 'analysis-result.v1';
  readonly execution_id: string;
  readonly input: NarrativeReference;
  readonly graph_version: string;
  readonly graph_config: Readonly<Record<string, unknown>>;
  readonly prompt_version: string;
  readonly prompt_sha256: string;
  readonly inference_config: Readonly<Record<string, unknown>>;
  readonly retrieval: RetrievalSummary;
  readonly status: AnalysisStatus;
  readonly evidence_semantics?: 'not_assessed';
  readonly published: AnalysisProposal | null;
  readonly review_reasons: readonly string[];
  readonly errors: readonly Readonly<Record<string, unknown>>[];
  readonly attempts: readonly Readonly<Record<string, unknown>>[];
}

export interface PublishedAnalysis {
  readonly job_id: string;
  readonly analysis_version: string;
  readonly result: AnalysisResult;
}

export interface HumanReview {
  readonly review_id: string;
  readonly report_id: string;
  readonly analysis_version: string;
  readonly decision: ReviewDecision;
  readonly corrected_label: TaxonomyLabel | null;
  readonly justification: string;
  readonly reviewer_id: string;
  readonly created_at: string;
}

export interface CreateHumanReviewRequest {
  readonly decision: ReviewDecision;
  readonly corrected_label?: TaxonomyLabel | null;
  readonly justification: string;
  readonly reviewer_id: string;
}

export interface PublishedAnalysisDetail {
  readonly job_id: string;
  readonly analysis_version: string;
  readonly narrative_version: string;
  readonly profile_id: string;
  readonly created_at: string;
  readonly result: AnalysisResult;
  readonly reviews: readonly HumanReview[];
}
