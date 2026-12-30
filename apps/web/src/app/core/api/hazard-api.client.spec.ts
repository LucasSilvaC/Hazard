import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { firstValueFrom } from 'rxjs';
import {
  AiOperationsResponse,
  AnalysisProfile,
  CreateHumanReviewRequest,
  HumanReview,
  IncidentListResponse,
  Job,
  OverviewResponse,
} from '../contracts';
import { ApiError } from './api-error';
import { HazardApiClient } from './hazard-api.client';

describe('HazardApiClient', () => {
  let client: HazardApiClient;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    client = TestBed.inject(HazardApiClient);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('sends only defined non-empty query parameters to listIncidents', async () => {
    const promise = firstValueFrom(
      client.listIncidents({
        q: '  ACN-100  ',
        job_state: 'succeeded',
        analysis_status: 'review_required',
        review_state: 'pending',
        limit: 25,
      }),
    );

    const req = httpMock.expectOne(
      (request) => request.url === '/v1/incidents',
    );
    expect(req.request.method).toBe('GET');
    expect(req.request.params.get('q')).toBe('ACN-100');
    expect(req.request.params.get('job_state')).toBe('succeeded');
    expect(req.request.params.get('analysis_status')).toBe('review_required');
    expect(req.request.params.get('review_state')).toBe('pending');
    expect(req.request.params.get('limit')).toBe('25');

    const payload: IncidentListResponse = { items: [], total: 0 };
    req.flush(payload);

    await expect(promise).resolves.toEqual(payload);
  });

  it('omits blank search query when listing incidents', async () => {
    const promise = firstValueFrom(client.listIncidents({ q: '   ' }));

    const req = httpMock.expectOne('/v1/incidents');
    expect(req.request.params.keys()).toEqual([]);
    req.flush({ items: [], total: 0 });

    await expect(promise).resolves.toEqual({ items: [], total: 0 });
  });

  it('URL-encodes reportId and analysisVersion path segments', async () => {
    const promise = firstValueFrom(
      client.scheduleAnalysis('ASRS/2026 #1', {
        narrative_version: 'v1',
        profile_id: 'deterministic.v1',
      }),
    );

    const req = httpMock.expectOne(
      '/v1/reports/ASRS%2F2026%20%231/analysis-jobs',
    );
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({
      narrative_version: 'v1',
      profile_id: 'deterministic.v1',
    });

    const job: Job = {
      job_id: '11111111-1111-4111-8111-111111111111',
      report_id: 'ASRS/2026 #1',
      narrative_version: 'v1',
      profile_id: 'deterministic.v1',
      state: 'queued',
      attempt_count: 0,
      max_attempts: 3,
      created_at: '2026-01-01T00:00:00Z',
      updated_at: '2026-01-01T00:00:00Z',
      available_at: '2026-01-01T00:00:00Z',
      lease_expires_at: null,
      last_error: null,
      analysis_version: null,
    };
    req.flush(job);

    await expect(promise).resolves.toEqual(job);
  });

  it('unwraps items envelope for listProfiles and listAnalysisReviews', async () => {
    const profilesPromise = firstValueFrom(client.listProfiles());
    const profilesReq = httpMock.expectOne('/v1/analysis-profiles');
    const profiles: readonly AnalysisProfile[] = [
      {
        profile_id: 'deterministic.v1',
        max_attempts: 3,
        lease_seconds: 30,
        retry_delay_seconds: 1,
      },
    ];
    profilesReq.flush({ items: profiles });
    await expect(profilesPromise).resolves.toEqual(profiles);

    const reviewsPromise = firstValueFrom(
      client.listAnalysisReviews('asrs-10', '22222222-2222-4222-8222-222222222222'),
    );
    const reviewsReq = httpMock.expectOne(
      '/v1/reports/asrs-10/analyses/22222222-2222-4222-8222-222222222222/reviews',
    );
    const reviews: readonly HumanReview[] = [
      {
        review_id: '33333333-3333-4333-8333-333333333333',
        report_id: 'asrs-10',
        analysis_version: '22222222-2222-4222-8222-222222222222',
        decision: 'approved',
        corrected_label: null,
        justification: 'Evidências coerentes com a narrativa.',
        reviewer_id: 'analista.maria',
        created_at: '2026-01-01T12:00:00Z',
      },
    ];
    reviewsReq.flush({ items: reviews });
    await expect(reviewsPromise).resolves.toEqual(reviews);
  });

  it('posts CreateHumanReviewRequest to the encoded reviews endpoint', async () => {
    const requestPayload: CreateHumanReviewRequest = {
      decision: 'corrected',
      corrected_label: 'Procedure',
      justification: 'A narrativa aponta desvio de procedimento na inspeção.',
      reviewer_id: 'analista.carlos',
    };

    const promise = firstValueFrom(
      client.createHumanReview(
        'rep/42',
        '44444444-4444-4444-8444-444444444444',
        requestPayload,
      ),
    );

    const req = httpMock.expectOne(
      '/v1/reports/rep%2F42/analyses/44444444-4444-4444-8444-444444444444/reviews',
    );
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(requestPayload);

    const created: HumanReview = {
      review_id: '55555555-5555-4555-8555-555555555555',
      report_id: 'rep/42',
      analysis_version: '44444444-4444-4444-8444-444444444444',
      decision: 'corrected',
      corrected_label: 'Procedure',
      justification: requestPayload.justification,
      reviewer_id: requestPayload.reviewer_id,
      created_at: '2026-01-02T10:00:00Z',
    };
    req.flush(created, { status: 201, statusText: 'Created' });

    await expect(promise).resolves.toEqual(created);
  });

  it('normalizes HTTP error envelopes into ApiError with Portuguese message', async () => {
    const promise = firstValueFrom(client.getIncident('missing-report'));

    const req = httpMock.expectOne('/v1/incidents/missing-report');
    req.flush(
      { error: 'report not found' },
      { status: 404, statusText: 'Not Found' },
    );

    let caught: unknown = null;
    try {
      await promise;
    } catch (error: unknown) {
      caught = error;
    }

    expect(caught).toBeInstanceOf(ApiError);
    if (caught instanceof ApiError) {
      expect(caught.status).toBe(404);
      expect(caught.detail).toBe('report not found');
      expect(caught.message).toContain('Registro não encontrado');
      expect(caught.message).toContain('report not found');
    }
  });

  it('normalizes network failure (status 0) into offline ApiError message', async () => {
    const promise = firstValueFrom(client.getHealth());

    const req = httpMock.expectOne('/healthz');
    req.error(new ProgressEvent('error'));

    let caught: unknown = null;
    try {
      await promise;
    } catch (error: unknown) {
      caught = error;
    }

    expect(caught).toBeInstanceOf(ApiError);
    if (caught instanceof ApiError) {
      expect(caught.status).toBe(0);
      expect(caught.message).toContain('Não foi possível conectar');
    }
  });

  it('calls GET /v1/overview with and without days query parameter', async () => {
    const overviewPayload: OverviewResponse = {
      window_days: 30,
      totals: {
        total_reports: 12,
        total_narratives: 14,
        total_analyses: 10,
        completed_analyses: 7,
        review_required_analyses: 3,
        pending_review_count: 4,
        reviewed_analyses_count: 6,
        active_jobs_count: 1,
        failed_jobs_count: 1,
      },
      taxonomy_distribution: [
        { label: 'Human Factors', engine_count: 4, human_corrected_count: 1 },
      ],
      review_decisions: { approved: 4, corrected: 1, rejected: 1 },
      daily_series: [
        {
          date: '2026-12-29',
          jobs_created: 2,
          completed_analyses: 1,
          review_required_analyses: 1,
          human_reviews: 1,
        },
      ],
    };

    const defaultPromise = firstValueFrom(client.getOverview());
    const defaultReq = httpMock.expectOne('/v1/overview');
    expect(defaultReq.request.method).toBe('GET');
    expect(defaultReq.request.params.keys()).toEqual([]);
    defaultReq.flush(overviewPayload);
    await expect(defaultPromise).resolves.toEqual(overviewPayload);

    const windowedPromise = firstValueFrom(client.getOverview(7));
    const windowedReq = httpMock.expectOne(
      (request) => request.url === '/v1/overview',
    );
    expect(windowedReq.request.method).toBe('GET');
    expect(windowedReq.request.params.get('days')).toBe('7');
    windowedReq.flush({ ...overviewPayload, window_days: 7 });
    await expect(windowedPromise).resolves.toEqual({
      ...overviewPayload,
      window_days: 7,
    });
  });

  it('calls GET /v1/ai-operations with trimmed profile_id and omits null or blank values', async () => {
    const opsPayload: AiOperationsResponse = {
      profile_id: null,
      available_profiles: ['deterministic.v1'],
      budgets: [],
      inference_summary: {
        currency: 'USD',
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

    const defaultPromise = firstValueFrom(client.getAiOperations());
    const defaultReq = httpMock.expectOne('/v1/ai-operations');
    expect(defaultReq.request.method).toBe('GET');
    expect(defaultReq.request.params.keys()).toEqual([]);
    defaultReq.flush(opsPayload);
    await expect(defaultPromise).resolves.toEqual(opsPayload);

    const nullPromise = firstValueFrom(client.getAiOperations(null));
    const nullReq = httpMock.expectOne('/v1/ai-operations');
    expect(nullReq.request.params.keys()).toEqual([]);
    nullReq.flush(opsPayload);
    await expect(nullPromise).resolves.toEqual(opsPayload);

    const blankPromise = firstValueFrom(client.getAiOperations('   '));
    const blankReq = httpMock.expectOne('/v1/ai-operations');
    expect(blankReq.request.params.keys()).toEqual([]);
    blankReq.flush(opsPayload);
    await expect(blankPromise).resolves.toEqual(opsPayload);

    const filteredPromise = firstValueFrom(
      client.getAiOperations('  deterministic.v1  '),
    );
    const filteredReq = httpMock.expectOne(
      (request) => request.url === '/v1/ai-operations',
    );
    expect(filteredReq.request.method).toBe('GET');
    expect(filteredReq.request.params.get('profile_id')).toBe(
      'deterministic.v1',
    );
    filteredReq.flush({ ...opsPayload, profile_id: 'deterministic.v1' });
    await expect(filteredPromise).resolves.toEqual({
      ...opsPayload,
      profile_id: 'deterministic.v1',
    });
  });

  it('normalizes HTTP error envelopes for getOverview and getAiOperations', async () => {
    const overviewPromise = firstValueFrom(client.getOverview(999));
    const overviewReq = httpMock.expectOne(
      (request) => request.url === '/v1/overview',
    );
    overviewReq.flush(
      { error: 'days must be between 1 and 365' },
      { status: 400, statusText: 'Bad Request' },
    );

    let overviewError: unknown = null;
    try {
      await overviewPromise;
    } catch (error: unknown) {
      overviewError = error;
    }

    expect(overviewError).toBeInstanceOf(ApiError);
    if (overviewError instanceof ApiError) {
      expect(overviewError.status).toBe(400);
      expect(overviewError.detail).toBe('days must be between 1 and 365');
      expect(overviewError.message).toContain('Dados inválidos');
    }

    const opsPromise = firstValueFrom(client.getAiOperations('broken.v1'));
    const opsReq = httpMock.expectOne(
      (request) => request.url === '/v1/ai-operations',
    );
    opsReq.flush(
      { error: 'database unavailable' },
      { status: 503, statusText: 'Service Unavailable' },
    );

    let opsError: unknown = null;
    try {
      await opsPromise;
    } catch (error: unknown) {
      opsError = error;
    }

    expect(opsError).toBeInstanceOf(ApiError);
    if (opsError instanceof ApiError) {
      expect(opsError.status).toBe(503);
      expect(opsError.detail).toBe('database unavailable');
      expect(opsError.message).toContain('Serviço temporariamente indisponível');
    }
  });
});
