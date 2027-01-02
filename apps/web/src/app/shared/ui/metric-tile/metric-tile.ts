import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { BadgeTone } from '../status-badge/status-badge';

const MARKER: Readonly<Record<BadgeTone, string>> = {
  neutral: 'bg-slate-300',
  info: 'bg-sky-600',
  success: 'bg-emerald-600',
  warning: 'bg-amber-500',
  danger: 'bg-rose-600',
  accent: 'bg-brand-600',
};

@Component({
  selector: 'hz-metric-tile',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="h-full bg-white px-4 py-3.5">
      <p class="flex items-center gap-2 text-sm text-slate-700">
        <span [class]="markerClasses()" aria-hidden="true"></span>
        {{ label() }}
      </p>
      <p class="mt-1 text-3xl font-semibold text-slate-950 tabular-nums">
        {{ value() }}
      </p>
      @if (hint()) {
        <p class="mt-1 text-xs text-slate-600">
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

  protected readonly markerClasses = computed(
    () => `h-2 w-2 shrink-0 ${MARKER[this.tone()]}`,
  );
}
