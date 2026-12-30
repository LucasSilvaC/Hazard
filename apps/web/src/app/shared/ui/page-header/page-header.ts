import { ChangeDetectionStrategy, Component, input } from '@angular/core';

@Component({
  selector: 'hz-page-header',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <header class="mb-6 flex flex-col gap-4 border-b border-slate-200 pb-5 sm:flex-row sm:items-end sm:justify-between">
      <div class="min-w-0 space-y-1">
        @if (eyebrow()) {
          <p class="text-xs font-semibold uppercase tracking-widest text-brand-700">
            {{ eyebrow() }}
          </p>
        }
        <h1 class="text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">
          {{ title() }}
        </h1>
        @if (subtitle()) {
          <p class="max-w-3xl text-sm leading-relaxed text-slate-600">
            {{ subtitle() }}
          </p>
        }
      </div>
      <div class="flex shrink-0 flex-wrap items-center gap-2">
        <ng-content select="[actions]" />
      </div>
    </header>
  `,
})
export class PageHeader {
  readonly title = input.required<string>();
  readonly subtitle = input<string | null>(null);
  readonly eyebrow = input<string | null>(null);
}
