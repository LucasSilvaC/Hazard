import { NgTemplateOutlet } from '@angular/common';
import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  Injector,
  afterNextRender,
  computed,
  effect,
  inject,
  input,
  linkedSignal,
  untracked,
  viewChild,
} from '@angular/core';
import { Params, RouterLink } from '@angular/router';
import { ProposalDisposition } from '../../core/contracts';
import {
  EmptyState,
  ErrorBanner,
  PageHeader,
  ReadMore,
  RefreshButton,
  StatusBadge,
  analysisStatusLabel,
  analysisStatusTone,
  formatDateTime,
  reviewDecisionLabel,
  reviewDecisionTone,
  reviewReasonLabel,
} from '../../shared/ui';
import { AnnotatedNarrative } from './components/annotated-narrative';
import { ReviewDecisionForm } from './components/review-decision-form';
import { ReviewHistoryList } from './components/review-history-list';
import { Finding, FindingQuote } from './engine-findings';
import {
  ReviewNeighbor,
  parseQueuePosition,
  positionQueryParams,
  queueQueryFromPosition,
  queueQueryParams,
} from './review-queue-query';
import { ReviewReportFacade } from './review-report.facade';

const COLLAPSED_FACTORS = 3;

interface PinnedItem {
  readonly item: number;
  /** Trecho escolhido; nulo quando a escolha partiu do grifo. */
  readonly start: number | null;
}

@Component({
  selector: 'hz-review-report-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  providers: [ReviewReportFacade],
  imports: [
    NgTemplateOutlet,
    RouterLink,
    PageHeader,
    RefreshButton,
    StatusBadge,
    EmptyState,
    ErrorBanner,
    AnnotatedNarrative,
    ReadMore,
    ReviewDecisionForm,
    ReviewHistoryList,
  ],
  templateUrl: './review-report-page.html',
})
export class ReviewReportPage {
  readonly reportId = input.required<string>();
  readonly analysisVersion = input.required<string>();
  /** Parâmetros da URL que lembram de onde, na fila, o relatório foi aberto. */
  readonly status = input<string>();
  readonly pos = input<string>();
  readonly size = input<string>();

  protected readonly facade = inject(ReviewReportFacade);
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly injector = inject(Injector);

  protected readonly analysisLabel = analysisStatusLabel;
  protected readonly analysisTone = analysisStatusTone;
  protected readonly decisionLabel = reviewDecisionLabel;
  protected readonly decisionTone = reviewDecisionTone;
  protected readonly reasonLabel = reviewReasonLabel;

  private readonly context = computed(() =>
    parseQueuePosition(this.status(), this.pos(), this.size()),
  );

  protected readonly backParams = computed<Params>(() => {
    const context = this.context();
    return context === null
      ? {}
      : queueQueryParams(queueQueryFromPosition(context));
  });

  protected readonly subtitle = computed(() => {
    const incident = this.facade.incident();
    const analysis = this.facade.analysis();
    return incident === null || analysis === null
      ? null
      : `ACN ${incident.acn}. Análise publicada em ${formatDateTime(analysis.created_at)}.`;
  });

  protected readonly narrativeExpanded = linkedSignal({
    source: this.analysisVersion,
    computation: () => false,
  });
  protected readonly allFactorsVisible = linkedSignal({
    source: this.analysisVersion,
    computation: () => false,
  });

  protected readonly factors = computed(
    () => this.facade.findings()?.factors ?? [],
  );
  protected readonly annotatedFindings = computed<readonly Finding[]>(() => {
    const findings = this.facade.findings();
    return [findings?.classification ?? [], this.factors()]
      .flat()
      .filter((finding) => finding.number !== null);
  });

  /** O clique fixa um item; o cursor e o foco destacam outro só enquanto durarem. */
  protected readonly pinned = linkedSignal<string, PinnedItem | null>({
    source: this.analysisVersion,
    computation: () => null,
  });
  protected readonly hoveredItem = linkedSignal<string, number | null>({
    source: this.analysisVersion,
    computation: () => null,
  });
  protected readonly activeItem = computed(
    () => this.hoveredItem() ?? this.pinned()?.item ?? null,
  );
  private readonly annotated = viewChild(AnnotatedNarrative);

  protected readonly visibleFactors = computed(() =>
    this.allFactorsVisible()
      ? this.factors()
      : this.factors().slice(0, COLLAPSED_FACTORS),
  );
  protected readonly canToggleFactors = computed(
    () => this.factors().length > COLLAPSED_FACTORS,
  );

  constructor() {
    effect(() => {
      const reportId = this.reportId();
      const analysisVersion = this.analysisVersion();
      const context = this.context();
      untracked(() => this.facade.load(reportId, analysisVersion, context));
    });
  }

  protected neighborParams(neighbor: ReviewNeighbor): Params {
    const context = this.context();
    return context === null
      ? {}
      : positionQueryParams({ ...context, position: neighbor.position });
  }

  protected onItemPointer(event: PointerEvent, finding: Finding): void {
    if (event.pointerType === 'mouse') {
      this.hoveredItem.set(finding.number);
    }
  }

  /** Fixa o item, abre o relato e rola até o trecho se ele estiver fora da vista. */
  protected toggleQuote(finding: Finding, quote: FindingQuote): void {
    if (finding.number === null || quote.span === null) {
      return;
    }
    const { start } = quote.span;
    const pinned = this.pinned();
    if (pinned?.item === finding.number && pinned.start === start) {
      this.pinned.set(null);
      return;
    }
    this.pinned.set({ item: finding.number, start });
    this.revealMark(start);
  }

  /** Caminho inverso: do grifo para o item da análise. */
  protected showItem(item: number): void {
    this.pinned.set({ item, start: null });
    this.hoveredItem.set(null);
    if (!this.visibleFactors().some((factor) => factor.number === item)) {
      this.allFactorsVisible.set(true);
    }
    this.afterRender(() => {
      this.host.nativeElement
        .querySelector(`[data-item="${item}"]`)
        ?.scrollIntoView({ block: 'nearest', behavior: this.scrollBehavior() });
    });
  }

  protected revealMark(start: number): void {
    this.narrativeExpanded.set(true);
    this.afterRender(() =>
      this.annotated()?.reveal(start, this.scrollBehavior()),
    );
  }

  private afterRender(action: () => void): void {
    afterNextRender(action, { injector: this.injector });
  }

  private scrollBehavior(): ScrollBehavior {
    return globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches
      ? 'auto'
      : 'smooth';
  }

  protected dispositionLabel(disposition: ProposalDisposition): string {
    switch (disposition) {
      case 'determined':
        return 'Determinada';
      case 'ambiguous':
        return 'Ambígua';
      case 'insufficient_evidence':
        return 'Evidência insuficiente';
    }
  }

  protected itemClasses(finding: Finding): string {
    const base = '-mx-3 flex scroll-mt-40 scroll-mb-24 gap-3 border px-3 py-3 transition-colors';
    return finding.number !== null && finding.number === this.activeItem()
      ? `${base} border-amber-400 bg-amber-50`
      : `${base} border-transparent`;
  }

  protected quoteClasses(finding: Finding): string {
    const base =
      'block w-full cursor-pointer rounded-md border px-3 py-2 text-left font-serif text-[0.9375rem] leading-snug break-words transition-colors';
    return finding.number === this.activeItem()
      ? `${base} border-amber-700 bg-amber-300 text-slate-950 hover:bg-amber-200`
      : `${base} border-amber-200 bg-amber-50 text-amber-950 hover:border-amber-500 hover:bg-amber-100`;
  }
}
