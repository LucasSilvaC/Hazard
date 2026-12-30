export const TAXONOMY_LABELS = [
  'Human Factors',
  'Aircraft',
  'Procedure',
  'Company Policy',
  'Documentation',
  'Parts and Tools',
  'Other Operations',
] as const;

export type TaxonomyLabel = (typeof TAXONOMY_LABELS)[number];

export const REVIEW_DECISIONS = ['approved', 'corrected', 'rejected'] as const;

export type ReviewDecision = (typeof REVIEW_DECISIONS)[number];

export const JOB_STATES = ['queued', 'running', 'succeeded', 'failed'] as const;

export type JobState = (typeof JOB_STATES)[number];

export const ANALYSIS_STATUSES = [
  'completed',
  'review_required',
  'technical_failure',
] as const;

export type AnalysisStatus = (typeof ANALYSIS_STATUSES)[number];

export const PUBLISHED_ANALYSIS_STATUSES = [
  'completed',
  'review_required',
] as const;

export type PublishedAnalysisStatus = (typeof PUBLISHED_ANALYSIS_STATUSES)[number];

export const PROPOSAL_DISPOSITIONS = [
  'determined',
  'ambiguous',
  'insufficient_evidence',
] as const;

export type ProposalDisposition = (typeof PROPOSAL_DISPOSITIONS)[number];

export function isTaxonomyLabel(value: unknown): value is TaxonomyLabel {
  return (
    typeof value === 'string' &&
    TAXONOMY_LABELS.some((label) => label === value)
  );
}
