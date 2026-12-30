import { ChangeDetectionStrategy, Component, input } from '@angular/core';

@Component({
  selector: 'hz-empty-state',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
      <div class="mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-slate-100 text-slate-500 ring-1 ring-slate-200">
        <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true">
          <path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5.586a1 1 0 0 1 .707.293l5.414 5.414a1 1 0 0 1 .293.707V19a2 2 0 0 1-2 2Z" />
        </svg>
      </div>
      <h2 class="text-base font-semibold text-slate-900">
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
}
