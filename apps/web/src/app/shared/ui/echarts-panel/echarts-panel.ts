import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  computed,
  effect,
  inject,
  input,
  viewChild,
} from '@angular/core';
import {
  ECHARTS_FACTORY,
  EChartsCoreOption,
  EChartsLikeInstance,
} from './echarts-setup';

@Component({
  selector: 'hz-echarts-panel',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (empty()) {
      <div
        [class]="emptyContainerClasses()"
        role="status"
        [attr.aria-label]="ariaLabel()"
      >
        <p class="max-w-sm text-center text-sm text-slate-500">
          {{ emptyMessage() }}
        </p>
      </div>
    } @else {
      <div
        #chartHost
        [class]="hostClasses()"
        role="img"
        [attr.aria-label]="ariaLabel()"
      ></div>
    }
  `,
})
export class EChartsPanel {
  readonly option = input.required<EChartsCoreOption>();
  readonly heightClass = input<string>('h-72');
  readonly ariaLabel = input<string>('Gráfico operacional');
  readonly empty = input<boolean>(false);
  readonly emptyMessage = input<string>(
    'Sem dados suficientes para exibir o gráfico.',
  );

  private readonly chartHost =
    viewChild<ElementRef<HTMLDivElement>>('chartHost');
  private readonly destroyRef = inject(DestroyRef);
  private readonly chartFactory = inject(ECHARTS_FACTORY);

  private chart: EChartsLikeInstance | null = null;
  private chartContainer: HTMLDivElement | null = null;
  private resizeObserver: ResizeObserver | null = null;

  protected readonly hostClasses = computed(
    () => `w-full ${this.heightClass()}`,
  );

  protected readonly emptyContainerClasses = computed(
    () =>
      `flex w-full items-center justify-center rounded-lg border border-dashed border-slate-200 bg-slate-50/70 px-4 ${this.heightClass()}`,
  );

  constructor() {
    this.destroyRef.onDestroy(() => {
      this.teardownChart();
    });

    effect(() => {
      const isEmpty = this.empty();
      const nextOption = this.option();
      const hostRef = this.chartHost();

      if (isEmpty || hostRef === undefined) {
        this.teardownChart();
        return;
      }

      const element = hostRef.nativeElement;
      if (this.chart !== null && this.chartContainer !== element) {
        this.teardownChart();
      }

      if (this.chart === null) {
        const instance = this.chartFactory(element, { renderer: 'canvas' });
        if (instance === null) {
          return;
        }
        this.chart = instance;
        this.chartContainer = element;
        this.attachResizeObserver(element);
      }

      this.chart.setOption(nextOption, { notMerge: true, lazyUpdate: true });
    });
  }

  private attachResizeObserver(element: HTMLDivElement): void {
    if (typeof ResizeObserver === 'undefined') {
      return;
    }

    this.resizeObserver = new ResizeObserver(() => {
      if (this.chart !== null) {
        this.chart.resize();
      }
    });
    this.resizeObserver.observe(element);
  }

  private teardownChart(): void {
    if (this.resizeObserver !== null) {
      this.resizeObserver.disconnect();
      this.resizeObserver = null;
    }

    if (this.chart !== null) {
      try {
        this.chart.dispose();
      } finally {
        this.chart = null;
        this.chartContainer = null;
      }
    } else {
      this.chartContainer = null;
    }
  }
}
