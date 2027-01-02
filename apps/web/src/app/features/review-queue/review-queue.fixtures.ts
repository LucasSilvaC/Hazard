import {
  HumanReview,
  IncidentDetail,
  ReviewQueueItem,
} from '../../core/contracts';

export function buildQueueItem(
  overrides: Partial<ReviewQueueItem> = {},
): ReviewQueueItem {
  return {
    report_id: 'ASRS-1001',
    acn: '1001',
    narrative_version: 'v1',
    profile_id: 'deterministic.v1',
    job_id: '11111111-1111-4111-8111-111111111111',
    analysis_version: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    analysis_status: 'review_required',
    classification_label: null,
    review_reasons: ['insufficient evidence in narrative'],
    narrative_excerpt: 'Hydraulic pressure dropped during climb.',
    created_at: '2026-04-01T10:00:00Z',
    review_count: 0,
    latest_review: null,
    ...overrides,
  };
}

export function buildIncidentDetail(
  analysisVersion: string,
  reviews: readonly HumanReview[] = [],
): IncidentDetail {
  return {
    report_id: 'ASRS-1001',
    acn: '1001',
    narratives: [
      {
        report_id: 'ASRS-1001',
        narrative_version: 'v1',
        source_revision: 'asrs-2026',
        group_id: 'grp-1',
        narrative_sha256: 'a'.repeat(64),
        narrative:
          'During maintenance inspection the panel latch remained loose and the checklist step was skipped.',
      },
    ],
    jobs: [],
    analyses: [
      {
        job_id: '11111111-1111-4111-8111-111111111111',
        analysis_version: analysisVersion,
        narrative_version: 'v1',
        profile_id: 'deterministic.v1',
        created_at: '2026-04-01T10:00:00Z',
        result: {
          schema_version: 'analysis-result.v1',
          execution_id: 'exec-1',
          input: {
            report_id: 'ASRS-1001',
            group_id: 'grp-1',
            narrative_version: 'v1',
            narrative_sha256: 'a'.repeat(64),
          },
          graph_version: 'graph.v1',
          graph_config: {},
          prompt_version: 'prompt.v1',
          prompt_sha256: 'b'.repeat(64),
          inference_config: {},
          retrieval: { cases: [] },
          status: 'completed',
          evidence_semantics: 'not_assessed',
          published: {
            schema_version: 'analysis-proposal.v1',
            report_id: 'ASRS-1001',
            narrative_version: 'v1',
            narrative_sha256: 'a'.repeat(64),
            disposition: 'determined',
            classification: {
              label: 'Procedure',
              evidence: [{ quote: 'the checklist step was skipped' }],
            },
            factors: [
              {
                statement: 'Panel latch not secured during inspection',
                evidence: [{ quote: 'panel latch remained loose' }],
              },
            ],
            uncertainty_reasons: [],
          },
          review_reasons: [],
          errors: [],
          attempts: [],
        },
        reviews,
      },
    ],
  };
}
