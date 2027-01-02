import { ChangeDetectionStrategy, Component, input } from '@angular/core';

@Component({
  selector: 'hz-page-header',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <header class="mb-8 flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between lg:gap-10">
      <div class="min-w-0">
        <h1 class="text-3xl leading-tight font-semibold tracking-[-0.02em] break-words text-slate-950 sm:text-4xl">
          {{ title() }}
        </h1>
        @if (subtitle()) {
          <p class="mt-2 text-base text-pretty text-slate-600">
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
}
