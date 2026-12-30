import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { BadgeTone } from '../status-badge/status-badge';

const ACCENT_BORDER: Readonly<Record<BadgeTone, string>> = {
  neutral: 'border-t-slate-300',
  info: 'border-t-sky-500',
  success: 'border-t-emerald-500',
  warning: 'border-t-amber-500',
  danger: 'border-t-rose-500',
  accent: 'border-t-brand-500',
};

const VALUE_COLOR: Readonly<Record<BadgeTone, string>> = {
  neutral: 'text-slate-950',
  info: 'text-sky-900',
  success: 'text-emerald-900',
  warning: 'text-amber-900',
  danger: 'text-rose-900',
  accent: 'text-brand-700',
};

@Component({
  selector: 'hz-metric-tile',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div [class]="cardClasses()">
      <p class="text-xs font-semibold uppercase tracking-wider text-slate-500">
        {{ label() }}
      </p>
      <p [class]="valueClasses()">
        {{ value() }}
      </p>
      @if (hint()) {
        <p class="mt-1 text-xs text-slate-500">
          {{ hint() }}
        </p>
      }
    </div>
  `,
})
export class MetricTile {
  readonly label = input.required<string>();
  readonly value = input.required<string | number>();
  readonly hint = input<string | null>(null);
  readonly tone = input<BadgeTone>('neutral');

  protected readonly cardClasses = computed(
    () =>
      `rounded-xl border border-slate-200 border-t-2 bg-white px-4 py-3.5 shadow-xs ${ACCENT_BORDER[this.tone()]}`,
  );

  protected readonly valueClasses = computed(
    () =>
      `mt-1.5 text-2xl font-bold tracking-tight tabular-nums ${VALUE_COLOR[this.tone()]}`,
  );
}
