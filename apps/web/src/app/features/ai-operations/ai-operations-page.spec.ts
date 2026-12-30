import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { ECHARTS_FACTORY, EChartsFactory, formatCurrency } from '../../shared/ui';
import { AiOperationsPage } from './ai-operations-page';
import { emptyOperations, populatedOperations } from './ai-operations.fixtures';

describe('AiOperationsPage', () => {
  let http: HttpTestingController;
  const chartFactory = vi.fn<EChartsFactory>(() => ({
    setOption: vi.fn(),
    resize: vi.fn(),
    dispose: vi.fn(),
  }));

  beforeEach(() => {
    chartFactory.mockClear();
    TestBed.configureTestingModule({
      imports: [AiOperationsPage],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter([]),
        { provide: ECHARTS_FACTORY, useValue: chartFactory },
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('renders loading then an honest empty state with an incidents link', () => {
    const fixture = TestBed.createComponent(AiOperationsPage);
    fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    expect(root.textContent).toContain('Carregando telemetria');
    http.expectOne('/v1/ai-operations').flush(emptyOperations());
    fixture.detectChanges();
    expect(root.textContent).toContain('Nenhuma atividade do motor registrada');
    expect(root.querySelector('a[href="/incidents"]')).not.toBeNull();
    expect(chartFactory).not.toHaveBeenCalled();
  });

  it('renders real costs, cache, errors, versions and two charts with overrun/unknown alerts', () => {
    const fixture = TestBed.createComponent(AiOperationsPage);
    fixture.detectChanges();
    const payload = populatedOperations();
    http
      .expectOne('/v1/ai-operations')
      .flush({
        ...payload,
        budgets: payload.budgets.map((budget) => ({ ...budget, overrun: true })),
      });
    fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    expect(root.textContent).toContain('Excesso de custo registrado (overrun)');
    expect(root.textContent).toContain('Consumo indeterminado: 1');
    expect(root.textContent).toContain('provider_timeout');
    expect(root.textContent).toContain('graph.v1');
    expect(root.textContent).toContain('prompt.v2');
    expect(root.textContent).toContain('25,0%');
    expect(root.textContent).toContain('Entradas em inference_cache');
    expect(root.querySelectorAll('hz-echarts-panel')).toHaveLength(2);
    expect(chartFactory).toHaveBeenCalledTimes(2);
    const cost = Array.from(root.querySelectorAll('hz-metric-tile')).find((tile) =>
      tile.textContent?.includes('Custo por análise concluída'),
    );
    expect(cost?.textContent).toContain(formatCurrency(2, 'USD'));
  });

  it('shows unavailable unit cost with zero completed analyses and does not invent acceptance', () => {
    const fixture = TestBed.createComponent(AiOperationsPage);
    fixture.detectChanges();
    const payload = populatedOperations();
    http
      .expectOne('/v1/ai-operations')
      .flush({
        ...payload,
        inference_summary: {
          ...payload.inference_summary,
          completed_analyses: 0,
          cost_per_completed_analysis: null,
        },
      });
    fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    const cost = Array.from(root.querySelectorAll('hz-metric-tile')).find((tile) =>
      tile.textContent?.includes('Custo por análise concluída'),
    );
    expect(cost?.textContent).toContain('Indisponível');
    expect(cost?.textContent).toContain('não é aceite humano');
  });

  it('does not display mixed currency sums as monetary metrics', () => {
    const fixture = TestBed.createComponent(AiOperationsPage);
    fixture.detectChanges();
    const payload = populatedOperations();
    http
      .expectOne('/v1/ai-operations')
      .flush({ ...payload, inference_summary: { ...payload.inference_summary, currency: null } });
    fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    expect(root.textContent).toContain('moedas diferentes');
    for (const tile of root.querySelectorAll('hz-metric-tile')) {
      expect(tile.textContent).toContain('Indisponível');
    }
    expect(root.querySelector('table')?.textContent).toContain(formatCurrency(4, 'USD'));
  });

  it('applies profile filter and refresh through the UI', () => {
    const fixture = TestBed.createComponent(AiOperationsPage);
    fixture.detectChanges();
    http.expectOne('/v1/ai-operations').flush(populatedOperations());
    fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    const select = root.querySelector('select');
    if (select === null) throw new Error('Profile selector missing');
    select.value = 'other.v1';
    select.dispatchEvent(new Event('change'));
    fixture.detectChanges();
    http.expectOne('/v1/ai-operations?profile_id=other.v1').flush(emptyOperations());
    fixture.detectChanges();
    Array.from(root.querySelectorAll('button'))
      .find((button) => button.textContent?.trim() === 'Atualizar')
      ?.click();
    http.expectOne('/v1/ai-operations?profile_id=other.v1').flush(emptyOperations());
  });

  it('retries API errors through ErrorBanner', () => {
    const fixture = TestBed.createComponent(AiOperationsPage);
    fixture.detectChanges();
    http
      .expectOne('/v1/ai-operations')
      .flush({ error: 'operations unavailable' }, { status: 500, statusText: 'Error' });
    fixture.detectChanges();
    const root: HTMLElement = fixture.nativeElement;
    expect(root.querySelector('[role="alert"]')?.textContent).toContain('operations unavailable');
    Array.from(root.querySelectorAll('button'))
      .find((button) => button.textContent?.trim() === 'Tentar novamente')
      ?.click();
    http.expectOne('/v1/ai-operations').flush(populatedOperations());
    fixture.detectChanges();
    expect(root.textContent).toContain('Inventário de versões do motor');
  });
});
