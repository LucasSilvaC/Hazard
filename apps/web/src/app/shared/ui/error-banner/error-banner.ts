import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';

@Component({
  selector: 'hz-error-banner',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div
      role="alert"
      class="flex flex-col gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3.5 text-rose-950 sm:flex-row sm:items-start sm:justify-between"
    >
      <div class="flex items-start gap-3">
        <span class="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-rose-200/80 text-rose-800">
          <svg class="h-3.5 w-3.5" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
            <path fill-rule="evenodd" d="M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0Zm-8-5a.75.75 0 0 1 .75.75v4.5a.75.75 0 0 1-1.5 0v-4.5A.75.75 0 0 1 10 5Zm0 10a1 1 0 1 0 0-2 1 1 0 0 0 0 2Z" clip-rule="evenodd" />
          </svg>
        </span>
        <div class="space-y-0.5">
          <p class="text-sm font-semibold text-rose-950">{{ title() }}</p>
          <p class="text-sm text-rose-800">{{ message() }}</p>
        </div>
      </div>
      @if (showRetry()) {
        <button
          type="button"
          (click)="retry.emit()"
          class="cursor-pointer inline-flex shrink-0 items-center justify-center rounded-lg border border-rose-300 bg-white px-3 py-1.5 text-xs font-semibold text-rose-900 shadow-xs transition hover:bg-rose-100 focus:outline-none focus:ring-2 focus:ring-rose-500 focus:ring-offset-1"
        >
          {{ retryLabel() }}
        </button>
      }
    </div>
  `,
})
export class ErrorBanner {
  readonly message = input.required<string>();
  readonly title = input<string>('Falha ao carregar dados');
  readonly showRetry = input<boolean>(false);
  readonly retryLabel = input<string>('Tentar novamente');
  readonly retry = output<void>();
}
