import {
  ChangeDetectionStrategy,
  Component,
  computed,
  input,
  output,
} from '@angular/core';

export type PageSlot = number | 'gap-start' | 'gap-end';

/** Primeira, última e vizinhas da atual; lacunas só quando escondem duas ou mais páginas. */
export function buildPageSlots(page: number, pageCount: number): readonly PageSlot[] {
  if (pageCount <= 7) {
    return Array.from({ length: pageCount }, (_, index) => index + 1);
  }
  const start = Math.max(2, Math.min(page - 1, pageCount - 4));
  const end = Math.min(pageCount - 1, Math.max(page + 1, 5));
  const slots: PageSlot[] = [1];
  if (start === 3) {
    slots.push(2);
  } else if (start > 3) {
    slots.push('gap-start');
  }
  for (let current = start; current <= end; current += 1) {
    slots.push(current);
  }
  if (end === pageCount - 2) {
    slots.push(pageCount - 1);
  } else if (end < pageCount - 2) {
    slots.push('gap-end');
  }
  slots.push(pageCount);
  return slots;
}

const STEP_CLASSES =
  'cursor-pointer inline-flex h-10 items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 text-sm font-semibold text-slate-800 transition-colors hover:bg-slate-100 hover:text-slate-950 disabled:cursor-not-allowed disabled:opacity-45 disabled:hover:bg-white';

@Component({
  selector: 'hz-pagination',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="flex flex-col gap-4 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between">
      <div class="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm text-slate-600">
        <p aria-live="polite" class="tabular-nums">
          <strong class="font-semibold text-slate-900">{{ firstItem() }}–{{ lastItem() }}</strong>
          de
          <strong class="font-semibold text-slate-900">{{ total() }}</strong>
          {{ itemsLabel() }}
        </p>
        <label class="inline-flex items-center gap-2">
          <span>Por página</span>
          <select
            (change)="onPageSizeChange($event)"
            class="h-10 cursor-pointer rounded-md border border-slate-300 bg-white px-2 text-sm font-semibold text-slate-800 transition-colors hover:bg-slate-100"
          >
            @for (size of pageSizeOptions(); track size) {
              <option [value]="size" [selected]="size === pageSize()">{{ size }}</option>
            }
          </select>
        </label>
      </div>

      @if (pageCount() > 1) {
        <nav [attr.aria-label]="ariaLabel()" class="flex items-center justify-between gap-2">
          <button
            type="button"
            aria-label="Página anterior"
            [disabled]="page() <= 1"
            (click)="pageChange.emit(page() - 1)"
            [class]="stepClasses"
          >
            <svg class="h-4 w-4" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m12 5-5 5 5 5" /></svg>
            Anterior
          </button>

          <span class="text-sm text-slate-600 tabular-nums sm:hidden">
            {{ page() }} de {{ pageCount() }}
          </span>
          <ol class="hidden items-center gap-1 sm:flex">
            @for (slot of slots(); track slot) {
              <li>
                @if (slot === 'gap-start' || slot === 'gap-end') {
                  <span class="grid h-10 w-8 place-items-center text-slate-500" aria-hidden="true">…</span>
                } @else {
                  <button
                    type="button"
                    [attr.aria-label]="'Página ' + slot"
                    [attr.aria-current]="slot === page() ? 'page' : null"
                    (click)="selectPage(slot)"
                    [class]="pageClasses(slot)"
                  >
                    {{ slot }}
                  </button>
                }
              </li>
            }
          </ol>

          <button
            type="button"
            aria-label="Próxima página"
            [disabled]="page() >= pageCount()"
            (click)="pageChange.emit(page() + 1)"
            [class]="stepClasses"
          >
            Próxima
            <svg class="h-4 w-4" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m8 5 5 5-5 5" /></svg>
          </button>
        </nav>
      }
    </div>
  `,
})
export class Pagination {
  readonly page = input.required<number>();
  readonly pageSize = input.required<number>();
  readonly total = input.required<number>();
  readonly pageSizeOptions = input<readonly number[]>([10, 20, 50]);
  readonly itemsLabel = input<string>('itens');
  readonly ariaLabel = input<string>('Paginação');

  readonly pageChange = output<number>();
  readonly pageSizeChange = output<number>();

  protected readonly stepClasses = STEP_CLASSES;

  protected readonly pageCount = computed(() =>
    Math.max(1, Math.ceil(this.total() / this.pageSize())),
  );
  protected readonly slots = computed(() =>
    buildPageSlots(this.page(), this.pageCount()),
  );
  protected readonly firstItem = computed(() =>
    this.total() === 0 ? 0 : (this.page() - 1) * this.pageSize() + 1,
  );
  protected readonly lastItem = computed(() =>
    Math.min(this.total(), this.page() * this.pageSize()),
  );

  protected selectPage(page: number): void {
    if (page !== this.page()) {
      this.pageChange.emit(page);
    }
  }

  protected onPageSizeChange(event: Event): void {
    if (event.target instanceof HTMLSelectElement) {
      this.pageSizeChange.emit(Number(event.target.value));
    }
  }

  protected pageClasses(slot: number): string {
    const base =
      'grid h-10 min-w-10 cursor-pointer place-items-center rounded-md px-2 text-sm font-semibold tabular-nums transition-colors';
    return slot === this.page()
      ? `${base} bg-brand-600 text-white hover:bg-brand-700`
      : `${base} text-slate-700 hover:bg-slate-200 hover:text-slate-950`;
  }
}
