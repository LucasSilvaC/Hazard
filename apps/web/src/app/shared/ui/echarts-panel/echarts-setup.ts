import { InjectionToken } from '@angular/core';
import { BarChart, LineChart, PieChart } from 'echarts/charts';
import {
  GridComponent,
  LegendComponent,
  TooltipComponent,
} from 'echarts/components';
import {
  EChartsCoreOption,
  EChartsInitOpts,
  SetOptionOpts,
  init,
  use,
} from 'echarts/core';
import { CanvasRenderer } from 'echarts/renderers';

export type { EChartsCoreOption };

export interface EChartsLikeInstance {
  setOption(option: EChartsCoreOption, opts?: SetOptionOpts): void;
  resize(): void;
  dispose(): void;
}

export type EChartsFactory = (
  container: HTMLElement,
  opts?: EChartsInitOpts,
) => EChartsLikeInstance | null;

let registered = false;

export function ensureEChartsRegistered(): void {
  if (registered) {
    return;
  }
  use([
    BarChart,
    LineChart,
    PieChart,
    GridComponent,
    TooltipComponent,
    LegendComponent,
    CanvasRenderer,
  ]);
  registered = true;
}

function hasCanvas2DContext(): boolean {
  if (typeof document === 'undefined') {
    return false;
  }
  if (
    typeof navigator !== 'undefined' &&
    /\bjsdom\b/i.test(navigator.userAgent)
  ) {
    return false;
  }
  try {
    const canvas = document.createElement('canvas');
    return (
      typeof canvas.getContext === 'function' && canvas.getContext('2d') !== null
    );
  } catch {
    return false;
  }
}

export function createDefaultEChartsInstance(
  container: HTMLElement,
  opts?: EChartsInitOpts,
): EChartsLikeInstance | null {
  if (!hasCanvas2DContext()) {
    return null;
  }
  ensureEChartsRegistered();
  try {
    return init(container, undefined, { renderer: 'canvas', ...opts });
  } catch {
    return null;
  }
}

export const ECHARTS_FACTORY = new InjectionToken<EChartsFactory>(
  'HAZARD_ECHARTS_FACTORY',
  {
    providedIn: 'root',
    factory: () => createDefaultEChartsInstance,
  },
);
