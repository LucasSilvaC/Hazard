import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  afterNextRender,
  computed,
  inject,
  input,
  model,
  signal,
  viewChild,
} from '@angular/core';

/** Folga que evita um "ler mais" que revelaria só duas ou três linhas. */
const TOLERANCE_PX = 72;

/**
 * Recolhe conteúdo longo na altura indicada. Conteúdo que já cabe aparece
 * inteiro e sem botão. Controles focáveis dentro dele devem pedir `expanded` ao
 * receber foco, para não ficarem focados fora da vista.
 */
@Component({
  selector: 'hz-read-more',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { class: 'block' },
  template: `
    <div
      class="overflow-hidden"
      [style.max-height.px]="clamped() ? collapsedHeight() : null"
      [class.hz-read-more--clamped]="clamped() && overflowing()"
    >
      <div #content class="flow-root"><ng-content /></div>
    </div>
    @if (overflowing()) {
      <button
        type="button"
        [attr.aria-expanded]="expanded()"
        (click)="expanded.set(!expanded())"
        class="group mt-2 inline-flex min-h-10 cursor-pointer items-center gap-1.5 text-sm font-semibold text-brand-600 transition-colors hover:text-brand-800"
      >
        <span class="underline decoration-brand-300 underline-offset-4 group-hover:decoration-brand-700">
          {{ expanded() ? lessLabel() : moreLabel() }}
        </span>
        <svg
          class="h-4 w-4 transition-transform"
          [class.rotate-180]="expanded()"
          viewBox="0 0 20 20"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          aria-hidden="true"
        ><path d="m5 8 5 5 5-5" /></svg>
      </button>
    }
  `,
  styles: `
    .hz-read-more--clamped {
      mask-image: linear-gradient(to bottom, #000 calc(100% - 4.5rem), transparent);
    }
  `,
})
export class ReadMore {
  readonly collapsedHeight = input<number>(160);
  readonly moreLabel = input<string>('Ler mais');
  readonly lessLabel = input<string>('Ler menos');
  readonly expanded = model<boolean>(false);

  private readonly content = viewChild.required<ElementRef<HTMLElement>>('content');
  private readonly contentHeight = signal<number | null>(null);

  protected readonly overflowing = computed(() => {
    const height = this.contentHeight();
    return height !== null && height > this.collapsedHeight() + TOLERANCE_PX;
  });
  protected readonly clamped = computed(
    () =>
      !this.expanded() && (this.contentHeight() === null || this.overflowing()),
  );

  constructor() {
    const destroyRef = inject(DestroyRef);
    afterNextRender(() => {
      const element = this.content().nativeElement;
      const measure = (): void => this.contentHeight.set(element.offsetHeight);
      measure();
      if (typeof ResizeObserver === 'undefined') {
        return;
      }
      const observer = new ResizeObserver(measure);
      observer.observe(element);
      destroyRef.onDestroy(() => observer.disconnect());
    });
  }
}
