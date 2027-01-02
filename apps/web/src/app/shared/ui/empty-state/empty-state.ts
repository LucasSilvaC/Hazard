import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { ArtificialHorizon, FlightRecorder } from '../instruments/instruments';

export type EmptyStateIllustration = 'none' | 'recorder' | 'horizon';

@Component({
  selector: 'hz-empty-state',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [ArtificialHorizon, FlightRecorder],
  host: { class: 'block' },
  template: `
    <section class="flex h-full flex-col items-center justify-center rounded-xl border border-slate-200 bg-white px-6 py-12 text-center">
      @switch (illustration()) {
        @case ('recorder') {
          <hz-flight-recorder class="mb-5" />
        }
        @case ('horizon') {
          <hz-artificial-horizon class="mb-7" />
        }
      }
      <h2 class="text-lg font-semibold text-slate-900">
        {{ title() }}
      </h2>
      <p class="mt-1.5 max-w-lg text-sm leading-relaxed text-slate-600">
        {{ description() }}
      </p>
      <div class="mt-5 flex flex-wrap items-center justify-center gap-3">
        <ng-content />
      </div>
    </section>
  `,
})
export class EmptyState {
  readonly title = input.required<string>();
  readonly description = input.required<string>();
  readonly illustration = input<EmptyStateIllustration>('none');
}
