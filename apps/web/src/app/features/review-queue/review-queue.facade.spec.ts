import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import {
  HumanReview,
  IncidentDetail,
  ReviewQueueItem,
  ReviewQueueListResponse,
} from '../../core/contracts';
import { ReviewQueueFacade } from './review-queue.facade';

function buildQueueItem(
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

function buildIncidentDetail(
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

describe('ReviewQueueFacade', () => {
  let facade: ReviewQueueFacade;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        ReviewQueueFacade,
      ],
    });
    facade = TestBed.inject(ReviewQueueFacade);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('loads pending queue, auto-selects first item, loads incident detail, and derives evidences', () => {
    const firstItem = buildQueueItem({
      analysis_version: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    });
    const secondItem = buildQueueItem({
      report_id: 'ASRS-1002',
      acn: '1002',
      analysis_version: 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb',
      analysis_status: 'completed',
      classification_label: 'Procedure',
      review_reasons: [],
    });

    facade.loadQueue();

    const queueReq = httpMock.expectOne(
      (req) =>
        req.url === '/v1/review-queue' &&
        req.params.get('status') === 'pending',
    );
    expect(queueReq.request.method).toBe('GET');

    const queueResponse: ReviewQueueListResponse = {
      items: [firstItem, secondItem],
      total: 2,
    };
    queueReq.flush(queueResponse);

    expect(facade.items()).toEqual([firstItem, secondItem]);
    expect(facade.total()).toBe(2);
    expect(facade.selectedAnalysisVersion()).toBe(firstItem.analysis_version);
    expect(facade.selectedQueueItem()).toEqual(firstItem);

    const detailReq = httpMock.expectOne('/v1/incidents/ASRS-1001');
    expect(detailReq.request.method).toBe('GET');
    detailReq.flush(buildIncidentDetail(firstItem.analysis_version));

    expect(facade.detailLoading()).toBe(false);
    expect(facade.selectedAnalysis()?.analysis_version).toBe(
      firstItem.analysis_version,
    );
    expect(facade.selectedNarrative()?.narrative_version).toBe('v1');
    expect(facade.evidences()).toEqual([
      { quote: 'the checklist step was skipped' },
      { quote: 'panel latch remained loose' },
    ]);

    facade.toggleActiveQuote('panel latch remained loose');
    expect(facade.activeQuote()).toBe('panel latch remained loose');
    facade.toggleActiveQuote('panel latch remained loose');
    expect(facade.activeQuote()).toBeNull();
  });

  it('falls back from pending to all when deep-linked analysis is not in pending queue', () => {
    const targetVersion = 'cccccccc-cccc-4ccc-8ccc-cccccccccccc';
    const pendingItem = buildQueueItem({
      report_id: 'ASRS-1001',
      analysis_version: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    });
    const reviewedItem = buildQueueItem({
      report_id: 'ASRS-2002',
      acn: '2002',
      analysis_version: targetVersion,
      analysis_status: 'completed',
      classification_label: 'Aircraft',
      review_reasons: [],
      review_count: 1,
    });

    facade.loadQueue(targetVersion);

    const pendingReq = httpMock.expectOne(
      (req) =>
        req.url === '/v1/review-queue' &&
        req.params.get('status') === 'pending',
    );
    pendingReq.flush({ items: [pendingItem], total: 1 });

    expect(facade.statusFilter()).toBe('all');

    const allReq = httpMock.expectOne(
      (req) =>
        req.url === '/v1/review-queue' && req.params.get('status') === 'all',
    );
    allReq.flush({ items: [pendingItem, reviewedItem], total: 2 });

    expect(facade.selectedAnalysisVersion()).toBe(targetVersion);
    expect(facade.selectedQueueItem()).toEqual(reviewedItem);

    const detailReq = httpMock.expectOne('/v1/incidents/ASRS-2002');
    const detail = buildIncidentDetail(targetVersion);
    detailReq.flush({
      ...detail,
      report_id: 'ASRS-2002',
      acn: '2002',
    });

    expect(facade.selectedIncident()?.report_id).toBe('ASRS-2002');
    expect(facade.selectedAnalysis()?.analysis_version).toBe(targetVersion);
  });

  it('submits review via POST, reloads incident detail and queue, and keeps original analysis visible alongside new review', () => {
    const analysisVersion = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
    const pendingItem = buildQueueItem({ analysis_version: analysisVersion });

    facade.loadQueue();
    httpMock
      .expectOne(
        (req) =>
          req.url === '/v1/review-queue' &&
          req.params.get('status') === 'pending',
      )
      .flush({ items: [pendingItem], total: 1 });
    httpMock
      .expectOne('/v1/incidents/ASRS-1001')
      .flush(buildIncidentDetail(analysisVersion, []));

    facade.submitReview({
      decision: 'corrected',
      corrected_label: 'Documentation',
      justification: 'A instrução de manutenção omitia a etapa de trava.',
      reviewer_id: 'analista.silva',
    });

    expect(facade.submitting()).toBe(true);

    const postReq = httpMock.expectOne(
      `/v1/reports/ASRS-1001/analyses/${analysisVersion}/reviews`,
    );
    expect(postReq.request.method).toBe('POST');
    expect(postReq.request.body).toEqual({
      decision: 'corrected',
      corrected_label: 'Documentation',
      justification: 'A instrução de manutenção omitia a etapa de trava.',
      reviewer_id: 'analista.silva',
    });

    const createdReview: HumanReview = {
      review_id: 'dddddddd-dddd-4ddd-8ddd-dddddddddddd',
      report_id: 'ASRS-1001',
      analysis_version: analysisVersion,
      decision: 'corrected',
      corrected_label: 'Documentation',
      justification: 'A instrução de manutenção omitia a etapa de trava.',
      reviewer_id: 'analista.silva',
      created_at: '2026-04-01T12:00:00Z',
    };
    postReq.flush(createdReview, { status: 201, statusText: 'Created' });

    expect(facade.submitting()).toBe(false);
    expect(facade.lastSubmittedReview()).toEqual(createdReview);

    const reloadIncidentReq = httpMock.expectOne('/v1/incidents/ASRS-1001');
    expect(reloadIncidentReq.request.method).toBe('GET');
    reloadIncidentReq.flush(
      buildIncidentDetail(analysisVersion, [createdReview]),
    );

    const refreshQueueReq = httpMock.expectOne(
      (req) =>
        req.url === '/v1/review-queue' &&
        req.params.get('status') === 'pending',
    );
    expect(refreshQueueReq.request.method).toBe('GET');
    refreshQueueReq.flush({ items: [], total: 0 });

    expect(facade.items()).toEqual([]);
    expect(facade.selectedAnalysisVersion()).toBe(analysisVersion);
    expect(
      facade.selectedAnalysis()?.result.published?.classification?.label,
    ).toBe('Procedure');
    expect(facade.selectedAnalysis()?.reviews).toEqual([createdReview]);
  });

  it('captures API error message when review submission fails without losing selected analysis', () => {
    const analysisVersion = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
    const pendingItem = buildQueueItem({ analysis_version: analysisVersion });

    facade.loadQueue();
    httpMock
      .expectOne(
        (req) =>
          req.url === '/v1/review-queue' &&
          req.params.get('status') === 'pending',
      )
      .flush({ items: [pendingItem], total: 1 });
    httpMock
      .expectOne('/v1/incidents/ASRS-1001')
      .flush(buildIncidentDetail(analysisVersion, []));

    facade.submitReview({
      decision: 'approved',
      corrected_label: null,
      justification: 'Análise coerente.',
      reviewer_id: 'analista.silva',
    });

    const postReq = httpMock.expectOne(
      `/v1/reports/ASRS-1001/analyses/${analysisVersion}/reviews`,
    );
    postReq.flush(
      { error: 'justification is required' },
      { status: 400, statusText: 'Bad Request' },
    );

    expect(facade.submitting()).toBe(false);
    expect(facade.submitError()).toContain('justification is required');
    expect(facade.lastSubmittedReview()).toBeNull();
    expect(facade.selectedAnalysis()?.analysis_version).toBe(analysisVersion);
  });
});
