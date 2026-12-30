import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import {
  ASRSImportRequest,
  IncidentListResponse,
  Job,
  NarrativeVersionResponse,
} from '../../core/contracts';
import { IncidentsFacade } from './incidents.facade';

const SYNTHETIC_NARRATIVE =
  'The mechanic reported fatigue after a double shift. The panel fasteners were left loose.';
const SYNTHETIC_NARRATIVE_SHA256 =
  '35728cf340059567d37ab2aa928d905c7337dd6f5821849bff0944aca5036a4c';

describe('IncidentsFacade', () => {
  let facade: IncidentsFacade;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), IncidentsFacade],
    });
    facade = TestBed.inject(IncidentsFacade);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    facade.stopPolling();
    vi.useRealTimers();
    httpMock.verify();
  });

  it('loads incidents with filters, computes summary metrics, and resets filters', () => {
    facade.updateFilters({
      q: '900101',
      job_state: 'succeeded',
      analysis_status: 'completed',
      review_state: 'pending',
    });

    const filteredReq = httpMock.expectOne(
      (req) => req.url === '/v1/incidents',
    );
    expect(filteredReq.request.params.get('q')).toBe('900101');
    expect(filteredReq.request.params.get('job_state')).toBe('succeeded');
    expect(filteredReq.request.params.get('analysis_status')).toBe('completed');
    expect(filteredReq.request.params.get('review_state')).toBe('pending');

    const payload: IncidentListResponse = {
      items: [
        {
          report_id: 'asrs-900101',
          acn: '900101',
          narrative_count: 1,
          latest_narrative_version: 'v1',
          latest_job_id: '11111111-1111-4111-8111-111111111111',
          latest_job_state: 'succeeded',
          latest_profile_id: 'deterministic.v1',
          latest_analysis_version: '22222222-2222-4222-8222-222222222222',
          latest_analysis_status: 'completed',
          latest_classification_label: 'Human Factors',
          review_count: 0,
          latest_review_decision: null,
          updated_at: '2026-01-10T10:00:00Z',
        },
        {
          report_id: 'asrs-900102',
          acn: '900102',
          narrative_count: 1,
          latest_narrative_version: 'v1',
          latest_job_id: '33333333-3333-4333-8333-333333333333',
          latest_job_state: 'running',
          latest_profile_id: 'deterministic.v1',
          latest_analysis_version: null,
          latest_analysis_status: null,
          latest_classification_label: null,
          review_count: 0,
          latest_review_decision: null,
          updated_at: '2026-01-10T11:00:00Z',
        },
      ],
      total: 2,
    };
    filteredReq.flush(payload);

    expect(facade.incidents().length).toBe(2);
    expect(facade.total()).toBe(2);
    expect(facade.hasActiveFilters()).toBe(true);
    expect(facade.awaitingReviewCount()).toBe(1);
    expect(facade.completedCount()).toBe(1);
    expect(facade.inProgressCount()).toBe(1);

    facade.resetFilters();

    const resetReq = httpMock.expectOne('/v1/incidents');
    expect(resetReq.request.params.keys()).toEqual([]);
    resetReq.flush({ items: [], total: 0 });

    expect(facade.hasActiveFilters()).toBe(false);
    expect(facade.incidents().length).toBe(0);
  });

  it('computes exact UTF-8 SHA-256, imports ASRS report, schedules analysis, polls until succeeded, and refreshes list', async () => {
    vi.useFakeTimers();

    const runPromise = facade.importAndSchedule({
      acn: '900101',
      sourceRevision: 'asrs.synthetic.2026',
      reportId: 'synthetic-maintenance-1',
      groupId: 'synthetic-group-1',
      narrativeVersion: 'synthetic.v1',
      narrative: SYNTHETIC_NARRATIVE,
      profileId: 'deterministic.v1',
    });

    await vi.waitFor(() => {
      const matches = httpMock.match('/v1/imports/asrs');
      expect(matches.length).toBe(1);
      const importReq = matches[0];
      expect(importReq).toBeDefined();
      if (importReq !== undefined) {
        expect(importReq.request.method).toBe('POST');
        const body = importReq.request.body as ASRSImportRequest;
        expect(body.acn).toBe('900101');
        expect(body.source_revision).toBe('asrs.synthetic.2026');
        expect(body.input.report_id).toBe('synthetic-maintenance-1');
        expect(body.input.narrative_sha256).toBe(SYNTHETIC_NARRATIVE_SHA256);
        expect(body.input.narrative).toBe(SYNTHETIC_NARRATIVE);

        const importResponse: NarrativeVersionResponse = {
          report_id: 'synthetic-maintenance-1',
          narrative_version: 'synthetic.v1',
          narrative_sha256: SYNTHETIC_NARRATIVE_SHA256,
        };
        importReq.flush(importResponse);
      }
    });

    await vi.waitFor(() => {
      const matches = httpMock.match(
        '/v1/reports/synthetic-maintenance-1/analysis-jobs',
      );
      expect(matches.length).toBe(1);
      const scheduleReq = matches[0];
      expect(scheduleReq).toBeDefined();
      if (scheduleReq !== undefined) {
        expect(scheduleReq.request.method).toBe('POST');
        expect(scheduleReq.request.body).toEqual({
          narrative_version: 'synthetic.v1',
          profile_id: 'deterministic.v1',
        });

        const queuedJob: Job = {
          job_id: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
          report_id: 'synthetic-maintenance-1',
          narrative_version: 'synthetic.v1',
          profile_id: 'deterministic.v1',
          state: 'queued',
          attempt_count: 0,
          max_attempts: 3,
          created_at: '2026-01-10T10:00:00Z',
          updated_at: '2026-01-10T10:00:00Z',
          available_at: '2026-01-10T10:00:00Z',
          lease_expires_at: null,
          last_error: null,
          analysis_version: null,
        };
        scheduleReq.flush(queuedJob);
      }
    });

    const ok = await runPromise;
    expect(ok).toBe(true);
    expect(facade.importedReportId()).toBe('synthetic-maintenance-1');
    expect(facade.polling()).toBe(true);

    const initialRefresh = httpMock.expectOne('/v1/incidents');
    initialRefresh.flush({ items: [], total: 0 });

    await vi.advanceTimersByTimeAsync(1500);
    const pollReq1 = httpMock.expectOne(
      '/v1/analysis-jobs/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    );
    pollReq1.flush({
      job_id: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
      report_id: 'synthetic-maintenance-1',
      narrative_version: 'synthetic.v1',
      profile_id: 'deterministic.v1',
      state: 'running',
      attempt_count: 1,
      max_attempts: 3,
      created_at: '2026-01-10T10:00:00Z',
      updated_at: '2026-01-10T10:00:02Z',
      available_at: '2026-01-10T10:00:00Z',
      lease_expires_at: '2026-01-10T10:00:32Z',
      last_error: null,
      analysis_version: null,
    } satisfies Job);

    expect(facade.activeJob()?.state).toBe('running');
    expect(facade.polling()).toBe(true);

    await vi.advanceTimersByTimeAsync(1500);
    const pollReq2 = httpMock.expectOne(
      '/v1/analysis-jobs/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    );
    pollReq2.flush({
      job_id: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
      report_id: 'synthetic-maintenance-1',
      narrative_version: 'synthetic.v1',
      profile_id: 'deterministic.v1',
      state: 'succeeded',
      attempt_count: 1,
      max_attempts: 3,
      created_at: '2026-01-10T10:00:00Z',
      updated_at: '2026-01-10T10:00:04Z',
      available_at: '2026-01-10T10:00:00Z',
      lease_expires_at: null,
      last_error: null,
      analysis_version: 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb',
    } satisfies Job);

    expect(facade.activeJob()?.state).toBe('succeeded');
    expect(facade.polling()).toBe(false);

    const terminalRefresh = httpMock.expectOne('/v1/incidents');
    terminalRefresh.flush({ items: [], total: 0 });
  });

  it('imports without scheduling when profileId is null', async () => {
    const runPromise = facade.importAndSchedule({
      acn: '900102',
      sourceRevision: 'asrs.2026.01',
      reportId: 'asrs-only-import',
      groupId: 'maintenance-sample',
      narrativeVersion: 'v1',
      narrative: 'Técnico relatou falha de comunicação na troca de turno.',
      profileId: null,
    });

    await vi.waitFor(() => {
      const matches = httpMock.match('/v1/imports/asrs');
      expect(matches.length).toBe(1);
      const importReq = matches[0];
      if (importReq !== undefined) {
        const body = importReq.request.body as ASRSImportRequest;
        expect(body.input.narrative_sha256).toMatch(/^[0-9a-f]{64}$/);
        importReq.flush({
          report_id: 'asrs-only-import',
          narrative_version: 'v1',
          narrative_sha256: body.input.narrative_sha256,
        } satisfies NarrativeVersionResponse);
      }
    });

    const ok = await runPromise;
    expect(ok).toBe(true);
    expect(facade.importedReportId()).toBe('asrs-only-import');
    expect(facade.activeJob()).toBeNull();
    expect(facade.polling()).toBe(false);

    const listReq = httpMock.expectOne('/v1/incidents');
    listReq.flush({ items: [], total: 0 });
  });
});
