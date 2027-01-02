import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Mock } from 'vitest';
import { OverviewResponse, TAXONOMY_LABELS } from '../../core/contracts';
import {
  ECHARTS_FACTORY,
  EChartsFactory,
  EChartsLikeInstance,
} from '../../shared/ui';
import { OverviewPage } from './overview-page';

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
    daily_series: [],
  };
}

function buildPopulatedOverview(windowDays = 30): OverviewResponse {
  return {
    window_days: windowDays,
    totals: {
      total_reports: 14,
      total_narratives: 16,
      total_analyses: 10,
      completed_analyses: 6,
      review_required_analyses: 4,
      pending_review_count: 3,
      reviewed_analyses_count: 7,
      active_jobs_count: 1,
      failed_jobs_count: 0,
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
        jobs_created: 4,
        completed_analyses: 2,
        review_required_analyses: 1,
        human_reviews: 3,
      },
      {
        date: '2026-04-02',
        jobs_created: 6,
        completed_analyses: 4,
        review_required_analyses: 3,
        human_reviews: 4,
      },
    ],
  };
}

function createMockChartInstance(): {
  readonly instance: EChartsLikeInstance;
  readonly setOption: Mock<EChartsLikeInstance['setOption']>;
  readonly resize: Mock<EChartsLikeInstance['resize']>;
  readonly dispose: Mock<EChartsLikeInstance['dispose']>;
} {
  const setOption = vi.fn<EChartsLikeInstance['setOption']>();
  const resize = vi.fn<EChartsLikeInstance['resize']>();
  const dispose = vi.fn<EChartsLikeInstance['dispose']>();
  return {
    instance: { setOption, resize, dispose },
    setOption,
    resize,
    dispose,
  };
}

describe('OverviewPage', () => {
  let httpMock: HttpTestingController;
  let chartMocks: ReturnType<typeof createMockChartInstance>[];
  let chartFactorySpy: Mock<EChartsFactory>;

  beforeEach(() => {
    chartMocks = [];
    chartFactorySpy = vi.fn<EChartsFactory>(() => {
      const created = createMockChartInstance();
      chartMocks.push(created);
      return created.instance;
    });

    TestBed.configureTestingModule({
      imports: [OverviewPage],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter([]),
        { provide: ECHARTS_FACTORY, useValue: chartFactorySpy },
      ],
    });

    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('renders EmptyState with CTA link to /incidents when database is empty', () => {
    const fixture = TestBed.createComponent(OverviewPage);
    fixture.detectChanges();

    const req = httpMock.expectOne(
      (request) =>
        request.url === '/v1/overview' && request.params.get('days') === '30',
    );
    req.flush(buildEmptyOverview(30));
    fixture.detectChanges();

    const root: HTMLElement = fixture.nativeElement;
    expect(root.textContent).toContain('Nenhum dado operacional registrado ainda');

    const ctaLink = root.querySelector('a[href="/incidents"]');
    expect(ctaLink).not.toBeNull();
    expect(ctaLink?.textContent).toContain('Importar primeiro relato');
    expect(chartFactorySpy).not.toHaveBeenCalled();
  });

  it('renders KPI tiles and initializes three EChartsPanel instances with real payload', () => {
    const fixture = TestBed.createComponent(OverviewPage);
    fixture.detectChanges();

    const req = httpMock.expectOne(
      (request) =>
        request.url === '/v1/overview' && request.params.get('days') === '30',
    );
    req.flush(buildPopulatedOverview(30));
    fixture.detectChanges();

    const root: HTMLElement = fixture.nativeElement;
    const text = root.textContent ?? '';

    expect(text).toContain('Incidentes importados');
    expect(text).toContain('14');
    expect(text).toContain('Taxa de revisão necessária');
    expect(text).toContain('40,0%');
    expect(text).toContain('Pendências na fila');
    expect(text).toContain('Revisões registradas');
    expect(text).toContain('Evolução diária (30 dias)');
    expect(text).toContain('Taxonomia: motor × correção humana');
    expect(text).toContain('Decisões de revisão humana');
    expect(text).toContain('Totais de todo o histórico');
    expect(text).toContain('Série diária: últimos 30 dias (UTC)');

    expect(chartFactorySpy).toHaveBeenCalledTimes(3);
    for (const mockChart of chartMocks) {
      expect(mockChart.setOption).toHaveBeenCalledTimes(1);
    }

    const reviewQueueLink = root.querySelector('a[href="/review-queue"]');
    expect(reviewQueueLink).not.toBeNull();
  });

  it('switches window to 7d when clicking 7d button and fetches GET /v1/overview?days=7', () => {
    const fixture = TestBed.createComponent(OverviewPage);
    fixture.detectChanges();

    httpMock
      .expectOne(
        (request) =>
          request.url === '/v1/overview' && request.params.get('days') === '30',
      )
      .flush(buildPopulatedOverview(30));
    fixture.detectChanges();

    const root: HTMLElement = fixture.nativeElement;
    const buttons = Array.from(root.querySelectorAll('button'));
    const button7d = buttons.find((btn) => btn.textContent?.trim() === '7 dias');
    expect(button7d).toBeDefined();
    expect(button7d?.getAttribute('aria-pressed')).toBe('false');

    button7d?.click();
    fixture.detectChanges();

    expect(button7d?.getAttribute('aria-pressed')).toBe('true');

    const req7 = httpMock.expectOne(
      (request) =>
        request.url === '/v1/overview' && request.params.get('days') === '7',
    );
    req7.flush(buildPopulatedOverview(7));
    fixture.detectChanges();

    expect(root.textContent).toContain('Evolução diária (7 dias)');
  });

  it('renders ErrorBanner on API failure and retries on click', () => {
    const fixture = TestBed.createComponent(OverviewPage);
    fixture.detectChanges();

    const failedReq = httpMock.expectOne(
      (request) =>
        request.url === '/v1/overview' && request.params.get('days') === '30',
    );
    failedReq.flush(
      { error: 'overview aggregation failed' },
      { status: 500, statusText: 'Internal Server Error' },
    );
    fixture.detectChanges();

    const root: HTMLElement = fixture.nativeElement;
    const alert = root.querySelector('[role="alert"]');
    expect(alert).not.toBeNull();
    expect(alert?.textContent).toContain('overview aggregation failed');

    const retryButton = Array.from(root.querySelectorAll('button')).find(
      (btn) => btn.textContent?.trim() === 'Tentar novamente',
    );
    expect(retryButton).toBeDefined();

    retryButton?.click();
    fixture.detectChanges();

    const retryReq = httpMock.expectOne(
      (request) =>
        request.url === '/v1/overview' && request.params.get('days') === '30',
    );
    retryReq.flush(buildPopulatedOverview(30));
    fixture.detectChanges();

    expect(root.querySelector('[role="alert"]')).toBeNull();
    expect(root.textContent).toContain('Incidentes importados');
  });
});
