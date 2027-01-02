import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  computed,
  inject,
  input,
  output,
} from '@angular/core';
import { Finding, FindingSegment, buildFindingSegments } from '../engine-findings';

/** Narrativa com grifos numerados, ligados aos itens da análise. */
@Component({
  selector: 'hz-annotated-narrative',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { class: 'block' },
  template: `
    <div
      class="max-w-[72ch] px-0.5 font-serif text-base leading-8 break-words whitespace-pre-wrap text-slate-800"
      (focusin)="onFocusIn($event)"
    >@for (segment of segments(); track segment.start) {@if (segment.numbers.length > 0) {<mark
      role="button"
      tabindex="0"
      [attr.data-start]="segment.start"
      [attr.aria-pressed]="isActive(segment)"
      [title]="'Ver na análise: ' + (segment.numbers.length === 1 ? 'item ' : 'itens ') + segment.numbers.join(', ')"
      [class]="markClasses(segment)"
      (click)="pick(segment)"
      (keydown.enter)="pick(segment)"
      (keydown.space)="$event.preventDefault(); pick(segment)"
      (pointerenter)="onPointerEnter($event, segment)"
      (pointerleave)="hovered.emit(null)"
    >@for (number of segment.starting; track number) {<span
      class="mr-1 inline-block min-w-4.5 bg-amber-800 px-1 text-center align-[0.1em] font-sans text-[0.6875rem] leading-4.5 font-semibold text-white select-none"
    >{{ number }}</span>}{{ segment.text }}</mark>} @else {<span>{{ segment.text }}</span>}}</div>
  `,
})
export class AnnotatedNarrative {
  readonly narrative = input.required<string>();
  readonly findings = input.required<readonly Finding[]>();
  /** Item destacado no momento, fixado por clique ou sob o cursor. */
  readonly active = input<number | null>(null);

  readonly picked = output<number>();
  readonly hovered = output<number | null>();
  /** O foco do teclado chegou a um grifo que pode estar recolhido. */
  readonly keyboardFocused = output<number>();

  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);

  protected readonly segments = computed(() =>
    buildFindingSegments(this.narrative(), this.findings()),
  );

  /** Rola o mínimo necessário para mostrar o grifo que contém a posição. */
  reveal(position: number, behavior: ScrollBehavior): void {
    this.host.nativeElement
      .querySelector(`mark[data-start="${position}"]`)
      ?.scrollIntoView({ block: 'nearest', behavior });
  }

  protected isActive(segment: FindingSegment): boolean {
    const active = this.active();
    return active !== null && segment.numbers.includes(active);
  }

  /** Em trechos sobrepostos, cada clique passa ao próximo item que os cita. */
  protected pick(segment: FindingSegment): void {
    const current = segment.numbers.indexOf(this.active() ?? -1);
    const next = segment.numbers[(current + 1) % segment.numbers.length];
    if (next !== undefined) {
      this.picked.emit(next);
    }
  }

  protected onPointerEnter(event: PointerEvent, segment: FindingSegment): void {
    const first = segment.numbers[0];
    if (event.pointerType === 'mouse' && first !== undefined && !this.isActive(segment)) {
      this.hovered.emit(first);
    }
  }

  protected onFocusIn(event: FocusEvent): void {
    const target = event.target;
    if (target instanceof HTMLElement && target.matches('mark:focus-visible')) {
      this.keyboardFocused.emit(Number(target.dataset['start']));
    }
  }

  protected markClasses(segment: FindingSegment): string {
    const base =
      'cursor-pointer scroll-mt-40 scroll-mb-24 rounded-sm box-decoration-clone px-0.5 py-0.5 text-slate-950 transition-colors';
    return this.isActive(segment)
      ? `${base} bg-amber-300 ring-1 ring-amber-700 hover:bg-amber-200`
      : `${base} bg-amber-100 hover:bg-amber-200`;
  }
}
