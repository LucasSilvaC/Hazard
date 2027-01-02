import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';

/** Botão de atualizar do cabeçalho de página; o ícone gira enquanto carrega. */
@Component({
  selector: 'hz-refresh-button',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <button
      type="button"
      title="Atualizar"
      (click)="refresh.emit()"
      [disabled]="loading()"
      class="cursor-pointer grid h-10 w-10 place-items-center rounded-md border border-slate-300 bg-white text-slate-700 transition-colors hover:bg-slate-100 hover:text-slate-950 disabled:cursor-not-allowed disabled:opacity-60"
    >
      <svg
        class="h-4 w-4"
        [class.animate-spin]="loading()"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0 3.181 3.183a8.25 8.25 0 0 0 13.803-3.7M4.031 9.865a8.25 8.25 0 0 1 13.803-3.7l3.181 3.182m0-4.991v4.99" />
      </svg>
      <span class="sr-only">Atualizar</span>
    </button>
  `,
})
export class RefreshButton {
  readonly loading = input(false);
  readonly refresh = output<void>();
}
