import { TestBed } from '@angular/core/testing';
import { Mock } from 'vitest';
import { EChartsPanel } from './echarts-panel';
import {
  ECHARTS_FACTORY,
  EChartsCoreOption,
  EChartsFactory,
  EChartsLikeInstance,
  createDefaultEChartsInstance,
} from './echarts-setup';

interface ResizeObserverMockRecord {
  readonly observer: ResizeObserver;
  readonly callback: ResizeObserverCallback;
  readonly observe: Mock<(target: Element) => void>;
  readonly disconnect: Mock<() => void>;
}

describe('EChartsPanel', () => {
  let originalResizeObserver: typeof ResizeObserver | undefined;
  let observerRecords: ResizeObserverMockRecord[];

  beforeEach(() => {
    originalResizeObserver = globalThis.ResizeObserver;
    observerRecords = [];

    class MockResizeObserver implements ResizeObserver {
      private readonly record: ResizeObserverMockRecord;

      constructor(callback: ResizeObserverCallback) {
        this.record = {
          observer: this,
          callback,
          observe: vi.fn<(target: Element) => void>(),
          disconnect: vi.fn<() => void>(),
        };
        observerRecords.push(this.record);
      }

      observe(target: Element): void {
        this.record.observe(target);
      }

      unobserve(): void {
        return;
      }

      disconnect(): void {
        this.record.disconnect();
      }
    }

    globalThis.ResizeObserver = MockResizeObserver;
  });

  afterEach(() => {
    if (originalResizeObserver === undefined) {
      Reflect.deleteProperty(globalThis, 'ResizeObserver');
    } else {
      globalThis.ResizeObserver = originalResizeObserver;
    }
  });

  function createMockChart(): {
    readonly instance: EChartsLikeInstance;
    readonly setOption: Mock<EChartsLikeInstance['setOption']>;
    readonly resize: Mock<EChartsLikeInstance['resize']>;
    readonly dispose: Mock<EChartsLikeInstance['dispose']>;
  } {
    const setOption = vi.fn<EChartsLikeInstance['setOption']>();
    const resize = vi.fn<EChartsLikeInstance['resize']>();
    const dispose = vi.fn<EChartsLikeInstance['dispose']>();
    return {
      instance: {
        setOption,
        resize,
        dispose,
      },
      setOption,
      resize,
      dispose,
    };
  }

  it('initializes chart with option, updates on signal change, resizes, and disposes on destroy', () => {
    const mockChart = createMockChart();
    const factorySpy = vi.fn<EChartsFactory>(() => mockChart.instance);

    TestBed.configureTestingModule({
      imports: [EChartsPanel],
      providers: [{ provide: ECHARTS_FACTORY, useValue: factorySpy }],
    });

    const fixture = TestBed.createComponent(EChartsPanel);
    const initialOption: EChartsCoreOption = {
      xAxis: { type: 'category', data: ['01/12', '02/12'] },
      yAxis: { type: 'value' },
      series: [{ type: 'line', data: [1, 3] }],
    };

    fixture.componentRef.setInput('option', initialOption);
    fixture.componentRef.setInput('heightClass', 'h-80');
    fixture.componentRef.setInput('ariaLabel', 'Série diária de análises');
    fixture.detectChanges();

    const hostElement = fixture.nativeElement.querySelector('[role="img"]');
    expect(hostElement).not.toBeNull();
    expect(hostElement?.getAttribute('aria-label')).toBe(
      'Série diária de análises',
    );
    expect(hostElement?.className).toContain('h-80');

    expect(factorySpy).toHaveBeenCalledTimes(1);
    expect(factorySpy).toHaveBeenCalledWith(hostElement, {
      renderer: 'canvas',
    });
    expect(mockChart.setOption).toHaveBeenCalledTimes(1);
    expect(mockChart.setOption).toHaveBeenCalledWith(initialOption, {
      notMerge: true,
      lazyUpdate: true,
    });

    expect(observerRecords).toHaveLength(1);
    const observer = observerRecords[0];
    expect(observer?.observe).toHaveBeenCalledWith(hostElement);

    if (observer !== undefined) {
      observer.callback([], observer.observer);
    }
    expect(mockChart.resize).toHaveBeenCalledTimes(1);

    const updatedOption: EChartsCoreOption = {
      xAxis: { type: 'category', data: ['01/12', '02/12', '03/12'] },
      yAxis: { type: 'value' },
      series: [{ type: 'line', data: [1, 3, 5] }],
    };

    fixture.componentRef.setInput('option', updatedOption);
    fixture.detectChanges();

    expect(factorySpy).toHaveBeenCalledTimes(1);
    expect(mockChart.setOption).toHaveBeenCalledTimes(2);
    expect(mockChart.setOption).toHaveBeenLastCalledWith(updatedOption, {
      notMerge: true,
      lazyUpdate: true,
    });

    fixture.destroy();

    expect(observer?.disconnect).toHaveBeenCalledTimes(1);
    expect(mockChart.dispose).toHaveBeenCalledTimes(1);
  });

  it('renders empty state without initializing chart when empty is true', () => {
    const mockChart = createMockChart();
    const factorySpy = vi.fn<EChartsFactory>(() => mockChart.instance);

    TestBed.configureTestingModule({
      imports: [EChartsPanel],
      providers: [{ provide: ECHARTS_FACTORY, useValue: factorySpy }],
    });

    const fixture = TestBed.createComponent(EChartsPanel);
    fixture.componentRef.setInput('option', { series: [] });
    fixture.componentRef.setInput('empty', true);
    fixture.componentRef.setInput(
      'emptyMessage',
      'Nenhum dado operacional encontrado.',
    );
    fixture.detectChanges();

    expect(factorySpy).not.toHaveBeenCalled();
    expect(observerRecords).toHaveLength(0);
    expect(fixture.nativeElement.querySelector('[role="img"]')).toBeNull();
    expect(fixture.nativeElement.textContent).toContain(
      'Nenhum dado operacional encontrado.',
    );
  });

  it('disposes chart and disconnects ResizeObserver when switching to empty and reinitializes when non-empty', () => {
    const firstChart = createMockChart();
    const secondChart = createMockChart();
    const factorySpy = vi
      .fn<EChartsFactory>()
      .mockReturnValueOnce(firstChart.instance)
      .mockReturnValueOnce(secondChart.instance);

    TestBed.configureTestingModule({
      imports: [EChartsPanel],
      providers: [{ provide: ECHARTS_FACTORY, useValue: factorySpy }],
    });

    const fixture = TestBed.createComponent(EChartsPanel);
    const option: EChartsCoreOption = {
      series: [{ type: 'pie', data: [{ name: 'Aprovada', value: 2 }] }],
    };

    fixture.componentRef.setInput('option', option);
    fixture.componentRef.setInput('empty', false);
    fixture.detectChanges();

    expect(factorySpy).toHaveBeenCalledTimes(1);
    expect(observerRecords).toHaveLength(1);

    fixture.componentRef.setInput('empty', true);
    fixture.detectChanges();

    expect(firstChart.dispose).toHaveBeenCalledTimes(1);
    expect(observerRecords[0]?.disconnect).toHaveBeenCalledTimes(1);

    fixture.componentRef.setInput('empty', false);
    fixture.detectChanges();

    expect(factorySpy).toHaveBeenCalledTimes(2);
    expect(secondChart.setOption).toHaveBeenCalledTimes(1);
    expect(observerRecords).toHaveLength(2);

    fixture.destroy();

    expect(secondChart.dispose).toHaveBeenCalledTimes(1);
    expect(observerRecords[1]?.disconnect).toHaveBeenCalledTimes(1);
  });

  it('handles unavailable chart renderer gracefully without throwing', () => {
    const factorySpy = vi.fn<EChartsFactory>(() => null);

    TestBed.configureTestingModule({
      imports: [EChartsPanel],
      providers: [{ provide: ECHARTS_FACTORY, useValue: factorySpy }],
    });

    const fixture = TestBed.createComponent(EChartsPanel);
    fixture.componentRef.setInput('option', { series: [] });
    fixture.detectChanges();

    expect(factorySpy).toHaveBeenCalledTimes(1);
    expect(observerRecords).toHaveLength(0);
    expect(() => fixture.destroy()).not.toThrow();
  });

  it('returns cleanly from default factory in headless jsdom environment', () => {
    const host = document.createElement('div');
    const instance = createDefaultEChartsInstance(host, { renderer: 'canvas' });
    if (instance !== null) {
      instance.dispose();
    }
    expect(host).toBeInstanceOf(HTMLDivElement);
  });
});
