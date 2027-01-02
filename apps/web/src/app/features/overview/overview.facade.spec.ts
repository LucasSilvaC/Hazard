import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import {
  DailySeriesPoint,
  OverviewResponse,
  ReviewDecisionCounts,
  TAXONOMY_LABELS,
  TaxonomyDistributionItem,
} from '../../core/contracts';
import {
  buildDailySeriesChartOption,
  buildReviewDecisionsChartOption,
  buildTaxonomyChartOption,
} from './overview-charts';
import { CHART } from '../../shared/ui/echarts-panel/chart-theme';
import { OverviewFacade } from './overview.facade';

function buildEmptyOverview(windowDays = 30): OverviewResponse {
  return {
    window_days: windowDays,
    totals: {
      total_reports: 0,
      total_narratives: 0,
      total_analyses: 0,
      completed_analyses: 0,
      review_required_analyses: 0,
      pending_review_count: 0,
      reviewed_analyses_count: 0,
      active_jobs_count: 0,
      failed_jobs_count: 0,
    },
    taxonomy_distribution: TAXONOMY_LABELS.map((label) => ({
      label,
      engine_count: 0,
      human_corrected_count: 0,
    })),
    review_decisions: {
      approved: 0,
      corrected: 0,
      rejected: 0,
    },
    daily_series: [
      {
        date: '2026-04-01',
        jobs_created: 0,
        completed_analyses: 0,
        review_required_analyses: 0,
        human_reviews: 0,
      },
    ],
  };
}

function buildPopulatedOverview(windowDays = 30): OverviewResponse {
  return {
    window_days: windowDays,
    totals: {
      total_reports: 12,
      total_narratives: 15,
      total_analyses: 10,
      completed_analyses: 7,
      review_required_analyses: 3,
      pending_review_count: 4,
      reviewed_analyses_count: 6,
      active_jobs_count: 2,
      failed_jobs_count: 1,
    },
    taxonomy_distribution: [
      { label: 'Human Factors', engine_count: 4, human_corrected_count: 1 },
      { label: 'Aircraft', engine_count: 2, human_corrected_count: 0 },
      { label: 'Procedure', engine_count: 3, human_corrected_count: 2 },
      { label: 'Company Policy', engine_count: 0, human_corrected_count: 0 },
      { label: 'Documentation', engine_count: 1, human_corrected_count: 1 },
      { label: 'Parts and Tools', engine_count: 0, human_corrected_count: 0 },
      { label: 'Other Operations', engine_count: 0, human_corrected_count: 0 },
    ],
    review_decisions: {
      approved: 4,
      corrected: 2,
      rejected: 1,
    },
    daily_series: [
      {
        date: '2026-04-01',
        jobs_created: 5,
        completed_analyses: 3,
        review_required_analyses: 1,
        human_reviews: 2,
      },
      {
        date: '2026-04-02',
        jobs_created: 7,
        completed_analyses: 4,
        review_required_analyses: 2,
        human_reviews: 5,
      },
    ],
  };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

describe('OverviewFacade', () => {
  let facade: OverviewFacade;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        OverviewFacade,
      ],
    });
    facade = TestBed.inject(OverviewFacade);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('loads default 30d window and derives operational metrics', () => {
    expect(facade.windowDays()).toBe(30);
    expect(facade.data()).toBeNull();
    expect(facade.isEmpty()).toBe(false);
    expect(facade.reviewRequiredRate()).toBeNull();

    facade.load();
    expect(facade.loading()).toBe(true);

    const req = httpMock.expectOne(
      (request) =>
        request.url === '/v1/overview' && request.params.get('days') === '30',
    );
    expect(req.request.method).toBe('GET');
    req.flush(buildPopulatedOverview(30));

    expect(facade.loading()).toBe(false);
    expect(facade.error()).toBeNull();
    expect(facade.lastLoadedAt()).toBeInstanceOf(Date);
    expect(facade.isEmpty()).toBe(false);
    expect(facade.reviewRequiredRate()).toBeCloseTo(0.3, 6);
    expect(facade.totalHumanReviews()).toBe(7);
    expect(facade.hasDailyActivity()).toBe(true);
    expect(facade.hasTaxonomyActivity()).toBe(true);
    expect(facade.hasReviewDecisions()).toBe(true);
  });

  it('switches window to 7d and 90d and cancels in-flight request', () => {
    facade.setWindowDays(7);
    expect(facade.windowDays()).toBe(7);

    const req7 = httpMock.expectOne(
      (request) =>
        request.url === '/v1/overview' && request.params.get('days') === '7',
    );

    facade.setWindowDays(90);
    expect(req7.cancelled).toBe(true);
    expect(facade.windowDays()).toBe(90);

    const req90 = httpMock.expectOne(
      (request) =>
        request.url === '/v1/overview' && request.params.get('days') === '90',
    );
    req90.flush(buildPopulatedOverview(90));

    expect(facade.data()?.window_days).toBe(90);
    expect(facade.loading()).toBe(false);
  });

  it('detects empty database and returns null reviewRequiredRate when total_analyses is zero', () => {
    facade.load();

    const req = httpMock.expectOne(
      (request) =>
        request.url === '/v1/overview' && request.params.get('days') === '30',
    );
    req.flush(buildEmptyOverview(30));

    expect(facade.isEmpty()).toBe(true);
    expect(facade.reviewRequiredRate()).toBeNull();
    expect(facade.totalHumanReviews()).toBe(0);
    expect(facade.hasDailyActivity()).toBe(false);
    expect(facade.hasTaxonomyActivity()).toBe(false);
    expect(facade.hasReviewDecisions()).toBe(false);
  });

  it('treats database as non-empty when only active jobs exist and keeps reviewRequiredRate null', () => {
    const base = buildEmptyOverview(30);
    const activeOnly: OverviewResponse = {
      ...base,
      totals: {
        ...base.totals,
        active_jobs_count: 1,
      },
    };

    facade.load();
    httpMock
      .expectOne(
        (request) =>
          request.url === '/v1/overview' && request.params.get('days') === '30',
      )
      .flush(activeOnly);

    expect(facade.isEmpty()).toBe(false);
    expect(facade.reviewRequiredRate()).toBeNull();
  });

  it('captures API error and recovers on refresh retry', () => {
    facade.load();

    const failedReq = httpMock.expectOne(
      (request) =>
        request.url === '/v1/overview' && request.params.get('days') === '30',
    );
    failedReq.flush(
      { error: 'database unavailable' },
      { status: 503, statusText: 'Service Unavailable' },
    );

    expect(facade.loading()).toBe(false);
    expect(facade.error()).toContain('database unavailable');
    expect(facade.data()).toBeNull();

    facade.refresh();
    expect(facade.loading()).toBe(true);
    expect(facade.error()).toBeNull();

    const retryReq = httpMock.expectOne(
      (request) =>
        request.url === '/v1/overview' && request.params.get('days') === '30',
    );
    retryReq.flush(buildPopulatedOverview(30));

    expect(facade.loading()).toBe(false);
    expect(facade.error()).toBeNull();
    expect(facade.data()?.totals.total_reports).toBe(12);
  });
});

describe('overview-charts builders', () => {
  it('builds daily series chart option with formatted dates and four operational series', () => {
    const points: readonly DailySeriesPoint[] = [
      {
        date: '2026-04-01',
        jobs_created: 5,
        completed_analyses: 3,
        review_required_analyses: 1,
        human_reviews: 2,
      },
      {
        date: '2026-04-02',
        jobs_created: 2,
        completed_analyses: 4,
        review_required_analyses: 0,
        human_reviews: 3,
      },
    ];

    const option = buildDailySeriesChartOption(points);
    const xAxis = option['xAxis'];
    expect(isRecord(xAxis)).toBe(true);
    if (isRecord(xAxis)) {
      expect(xAxis['data']).toEqual(['01/04', '02/04']);
    }

    const series = option['series'];
    expect(Array.isArray(series)).toBe(true);
    if (Array.isArray(series)) {
      expect(series).toHaveLength(4);
      const names = series.map((item) =>
        isRecord(item) ? item['name'] : undefined,
      );
      expect(names).toEqual([
        'Concluídas',
        'Revisão necessária',
        'Revisões humanas',
        'Jobs criados',
      ]);

      const completed = series[0];
      const reviewRequired = series[1];
      const humanReviews = series[2];
      const jobsCreated = series[3];

      if (
        isRecord(completed) &&
        isRecord(reviewRequired) &&
        isRecord(humanReviews) &&
        isRecord(jobsCreated)
      ) {
        expect(completed['data']).toEqual([3, 4]);
        expect(completed['color']).toBe(CHART.success);
        expect(reviewRequired['data']).toEqual([1, 0]);
        expect(reviewRequired['color']).toBe(CHART.warning);
        expect(humanReviews['data']).toEqual([2, 3]);
        expect(humanReviews['color']).toBe(CHART.accent);
        expect(jobsCreated['data']).toEqual([5, 2]);
        expect(jobsCreated['color']).toBe(CHART.muted);
      }
    }
  });

  it('builds taxonomy chart option across all 7 official classes comparing engine and human corrections', () => {
    const partialItems: readonly TaxonomyDistributionItem[] = [
      { label: 'Procedure', engine_count: 6, human_corrected_count: 2 },
      { label: 'Human Factors', engine_count: 3, human_corrected_count: 1 },
    ];

    const option = buildTaxonomyChartOption(partialItems);
    const yAxis = option['yAxis'];
    expect(isRecord(yAxis)).toBe(true);
    if (isRecord(yAxis)) {
      expect(yAxis['data']).toEqual([...TAXONOMY_LABELS]);
    }

    const series = option['series'];
    expect(Array.isArray(series)).toBe(true);
    if (Array.isArray(series)) {
      expect(series).toHaveLength(2);
      const engineSeries = series[0];
      const correctedSeries = series[1];
      if (isRecord(engineSeries) && isRecord(correctedSeries)) {
        expect(engineSeries['name']).toBe('Proposta do motor');
        expect(engineSeries['data']).toEqual([3, 0, 6, 0, 0, 0, 0]);
        expect(correctedSeries['name']).toBe('Correção humana');
        expect(correctedSeries['data']).toEqual([1, 0, 2, 0, 0, 0, 0]);
      }
    }
  });

  it('builds review decisions donut chart option with required radius and colors', () => {
    const decisions: ReviewDecisionCounts = {
      approved: 5,
      corrected: 3,
      rejected: 1,
    };

    const option = buildReviewDecisionsChartOption(decisions);
    const series = option['series'];
    expect(Array.isArray(series)).toBe(true);
    if (Array.isArray(series)) {
      expect(series).toHaveLength(1);
      const donut = series[0];
      expect(isRecord(donut)).toBe(true);
      if (isRecord(donut)) {
        expect(donut['type']).toBe('pie');
        expect(donut['radius']).toEqual(['52%', '78%']);
        expect(donut['data']).toEqual([
          {
            name: 'Aprovadas',
            value: 5,
            itemStyle: { color: CHART.success },
          },
          {
            name: 'Corrigidas',
            value: 3,
            itemStyle: { color: CHART.info },
          },
          {
            name: 'Rejeitadas',
            value: 1,
            itemStyle: { color: CHART.danger },
          },
        ]);
      }
    }
  });
});
