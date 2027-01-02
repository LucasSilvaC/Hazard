import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  TestRequest,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { CreateHumanReviewRequest, HumanReview } from '../../core/contracts';
import { buildIncidentDetail, buildQueueItem } from './review-queue.fixtures';
import { ReviewReportFacade } from './review-report.facade';

const VERSION = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
const NEXT_VERSION = 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb';
const CONTEXT = { status: 'pending', position: 1, pageSize: 10 } as const;

describe('ReviewReportFacade', () => {
  let facade: ReviewReportFacade;
  let httpMock: HttpTestingController;

  const current = buildQueueItem({ analysis_version: VERSION });
  const following = buildQueueItem({
    report_id: 'ASRS-1002',
    analysis_version: NEXT_VERSION,
  });

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        ReviewReportFacade,
      ],
    });
    facade = TestBed.inject(ReviewReportFacade);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  function expectQueue(): TestRequest {
    return httpMock.expectOne(
      (request) => request.url === '/v1/review-queue',
    );
  }

  function expectIncident(): TestRequest {
    return httpMock.expectOne('/v1/incidents/ASRS-1001');
  }

  function openReport(): void {
    facade.load('ASRS-1001', VERSION, CONTEXT);
    expectIncident().flush(buildIncidentDetail(VERSION));
    expectQueue().flush({ items: [current, following], total: 2 });
  }

  it('reúne relato, análise, evidências e vizinhos', () => {
    openReport();
    expect(facade.analysis()?.analysis_version).toBe(VERSION);
    expect(facade.narrative()?.narrative_version).toBe('v1');
    expect(facade.findings()?.classification?.number).toBe(1);
    expect(facade.findings()?.factors[0]?.quotes[0]?.text).toBe(
      'panel latch remained loose',
    );
    expect(facade.neighbors()?.position).toBe(1);
    expect(facade.neighbors()?.next?.item).toEqual(following);
  });

  it('abre por link direto, sem posição na fila', () => {
    facade.load('ASRS-1001', VERSION, null);
    expectIncident().flush(buildIncidentDetail(VERSION));
    expect(facade.analysis()).not.toBeNull();
    expect(facade.neighbors()).toBeNull();
  });

  it('mantém o relatório legível quando a busca de vizinhos falha', () => {
    facade.load('ASRS-1001', VERSION, CONTEXT);
    expectIncident().flush(buildIncidentDetail(VERSION));
    expectQueue().flush(
      { error: 'review queue lookup failed' },
      { status: 500, statusText: 'Server Error' },
    );
    expect(facade.analysis()).not.toBeNull();
    expect(facade.neighbors()).toBeNull();
    expect(facade.error()).toBeNull();
  });

  it('registra a revisão, preserva a análise original e aponta o próximo pendente', () => {
    openReport();
    const payload: CreateHumanReviewRequest = {
      decision: 'corrected',
      corrected_label: 'Documentation',
      justification: 'A instrução de manutenção omitia a etapa de trava.',
      reviewer_id: 'analista.silva',
    };
    facade.submitReview(payload);
    expect(facade.submitting()).toBe(true);

    const post = httpMock.expectOne(
      `/v1/reports/ASRS-1001/analyses/${VERSION}/reviews`,
    );
    expect(post.request.method).toBe('POST');
    expect(post.request.body).toEqual(payload);
    const review: HumanReview = {
      review_id: 'dddddddd-dddd-4ddd-8ddd-dddddddddddd',
      report_id: 'ASRS-1001',
      analysis_version: VERSION,
      decision: 'corrected',
      corrected_label: 'Documentation',
      justification: payload.justification,
      reviewer_id: payload.reviewer_id,
      created_at: '2026-04-01T12:00:00Z',
    };
    post.flush(review, { status: 201, statusText: 'Created' });

    expectIncident().flush(buildIncidentDetail(VERSION, [review]));
    expectQueue().flush({ items: [following], total: 1 });

    expect(facade.submitting()).toBe(false);
    expect(facade.lastSubmittedReview()).toEqual(review);
    expect(facade.analysis()?.reviews).toEqual([review]);
    expect(facade.analysis()?.result.published?.classification?.label).toBe(
      'Procedure',
    );
    expect(facade.neighbors()?.position).toBeNull();
    expect(facade.neighbors()?.next?.item).toEqual(following);
    expect(facade.neighbors()?.next?.position).toBe(1);
  });

  it('mostra a falha do registro sem fechar o relatório', () => {
    openReport();
    facade.submitReview({
      decision: 'approved',
      corrected_label: null,
      justification: 'Análise coerente.',
      reviewer_id: 'analista.silva',
    });
    httpMock
      .expectOne(`/v1/reports/ASRS-1001/analyses/${VERSION}/reviews`)
      .flush(
        { error: 'justification is required' },
        { status: 400, statusText: 'Bad Request' },
      );
    expect(facade.submitting()).toBe(false);
    expect(facade.submitError()).toContain('justification is required');
    expect(facade.lastSubmittedReview()).toBeNull();
    expect(facade.analysis()?.analysis_version).toBe(VERSION);
  });

  it('descarta o estado do relatório anterior ao trocar de relatório', () => {
    openReport();
    facade.load('ASRS-1002', NEXT_VERSION, { ...CONTEXT, position: 2 });
    expect(facade.analysis()).toBeNull();
    expect(facade.neighbors()).toBeNull();
    httpMock.expectOne('/v1/incidents/ASRS-1002').flush(
      buildIncidentDetail(NEXT_VERSION),
    );
    expectQueue().flush({ items: [current, following], total: 2 });
  });
});
