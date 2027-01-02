import {
  ChangeDetectionStrategy,
  Component,
  computed,
  effect,
  inject,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Params, Router, RouterLink } from '@angular/router';
import {
  PublishedAnalysisStatus,
  ReviewQueueItem,
  ReviewQueueStatusFilter,
} from '../../core/contracts';
import {
  EmptyState,
  ErrorBanner,
  PageHeader,
  Pagination,
  RefreshButton,
  StatusBadge,
  analysisStatusTone,
  formatDateTime,
  reviewDecisionLabel,
  reviewDecisionTone,
  reviewReasonLabel,
} from '../../shared/ui';
import {
  PAGE_SIZE_OPTIONS,
  ReviewQueueQuery,
  parseQueueQuery,
  positionQueryParams,
  queueQueryParams,
} from './review-queue-query';
import { ReviewQueueFacade } from './review-queue.facade';

interface FilterTab {
  readonly value: ReviewQueueStatusFilter;
  readonly label: string;
}

const FILTER_TABS: readonly FilterTab[] = [
  { value: 'pending', label: 'Pendentes' },
  { value: 'reviewed', label: 'Revisadas' },
  { value: 'all', label: 'Todas' },
];

/** A API corta o trecho em 240 caracteres e apara espaços no fim. */
const TRUNCATED_EXCERPT_LENGTH = 236;
/** Acima disso o trecho pode passar das linhas visíveis na lista. */
const CLAMPED_EXCERPT_LENGTH = 90;

@Component({
  selector: 'hz-review-queue-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  providers: [ReviewQueueFacade],
  imports: [
    RouterLink,
    PageHeader,
    RefreshButton,
    StatusBadge,
    EmptyState,
    ErrorBanner,
    Pagination,
  ],
  templateUrl: './review-queue-page.html',
})
export class ReviewQueuePage {
  protected readonly facade = inject(ReviewQueueFacade);
  private readonly router = inject(Router);

  protected readonly filterTabs = FILTER_TABS;
  protected readonly pageSizeOptions = PAGE_SIZE_OPTIONS;

  protected readonly analysisTone = analysisStatusTone;
  protected readonly decisionLabel = reviewDecisionLabel;
  protected readonly decisionTone = reviewDecisionTone;
  protected readonly reasonLabel = reviewReasonLabel;
  protected readonly formatTimestamp = formatDateTime;

  protected readonly skeletonSlots = computed(() =>
    Array.from({ length: this.facade.query().pageSize }, (_, index) => index),
  );

  protected readonly emptyTitle = computed(() => {
    switch (this.facade.query().status) {
      case 'pending':
        return 'Nenhuma análise pendente na fila';
      case 'reviewed':
        return 'Nenhuma análise revisada ainda';
      default:
        return 'Nenhuma análise publicada disponível';
    }
  });

  protected readonly emptyDescription = computed(() => {
    switch (this.facade.query().status) {
      case 'pending':
        return 'Todas as análises publicadas já possuem revisão humana registrada ou nenhum relato foi analisado ainda.';
      case 'reviewed':
        return 'Registre a primeira revisão humana a partir da aba de pendentes ou consulte incidentes importados.';
      default:
        return 'Importe um relato ASRS e execute um job de análise para iniciar o fluxo de revisão humana.';
    }
  });

  constructor() {
    inject(ActivatedRoute)
      .queryParamMap.pipe(takeUntilDestroyed())
      .subscribe((params) => {
        this.facade.load(
          parseQueueQuery(
            params.get('status'),
            params.get('page'),
            params.get('size'),
          ),
        );
      });

    // Revisar itens encolhe a fila; uma página que deixou de existir volta à última.
    effect(() => {
      const { page, pageSize } = this.facade.query();
      const total = this.facade.total();
      const lastPage = Math.ceil(total / pageSize);
      if (!this.facade.loading() && total > 0 && page > lastPage) {
        this.navigate({ page: lastPage }, true);
      }
    });
  }

  protected setStatus(status: ReviewQueueStatusFilter): void {
    this.navigate({ status, page: 1 });
  }

  protected setPage(page: number): void {
    this.navigate({ page });
  }

  protected setPageSize(pageSize: number): void {
    const { page, pageSize: previous } = this.facade.query();
    const firstItemIndex = (page - 1) * previous;
    this.navigate({
      pageSize,
      page: Math.floor(firstItemIndex / pageSize) + 1,
    });
  }

  protected reportParams(index: number): Params {
    const { status, pageSize } = this.facade.query();
    return positionQueryParams({
      status,
      pageSize,
      position: this.facade.itemsOffset() + index + 1,
    });
  }

  protected isTruncated(item: ReviewQueueItem): boolean {
    return Array.from(item.narrative_excerpt).length >= TRUNCATED_EXCERPT_LENGTH;
  }

  protected hasMore(item: ReviewQueueItem): boolean {
    return item.narrative_excerpt.length > CLAMPED_EXCERPT_LENGTH;
  }

  protected priorityLabel(status: PublishedAnalysisStatus): string {
    return status === 'review_required' ? 'Revisão obrigatória' : 'Concluída';
  }

  private navigate(change: Partial<ReviewQueueQuery>, replaceUrl = false): void {
    void this.router.navigate(['/review-queue'], {
      queryParams: queueQueryParams({ ...this.facade.query(), ...change }),
      replaceUrl,
    });
  }
}
