import { DestroyRef, Injectable, inject, signal } from '@angular/core';
import { Subscription } from 'rxjs';
import { HazardApiClient, toApiError } from '../../core/api';
import { ReviewQueueItem } from '../../core/contracts';
import { ReviewQueueQuery } from './review-queue-query';

export interface NarrativePreview {
  readonly expanded: boolean;
  readonly loading: boolean;
  readonly narrative: string | null;
  readonly error: string | null;
}

const CLOSED_PREVIEW: NarrativePreview = {
  expanded: false,
  loading: false,
  narrative: null,
  error: null,
};

@Injectable()
export class ReviewQueueFacade {
  private readonly api = inject(HazardApiClient);

  private queueRequest: Subscription | null = null;
  private readonly previewRequests = new Subscription();

  private readonly queryState = signal<ReviewQueueQuery>({
    status: 'pending',
    page: 1,
    pageSize: 10,
  });
  private readonly itemsState = signal<readonly ReviewQueueItem[]>([]);
  private readonly itemsOffsetState = signal(0);
  private readonly totalState = signal(0);
  private readonly loadingState = signal(false);
  private readonly errorState = signal<string | null>(null);
  private readonly previewsState = signal<
    Readonly<Record<string, NarrativePreview>>
  >({});

  readonly query = this.queryState.asReadonly();
  readonly items = this.itemsState.asReadonly();
  /** Posição do primeiro item exibido; durante a troca de página ainda é a da anterior. */
  readonly itemsOffset = this.itemsOffsetState.asReadonly();
  readonly total = this.totalState.asReadonly();
  readonly loading = this.loadingState.asReadonly();
  readonly error = this.errorState.asReadonly();

  constructor() {
    inject(DestroyRef).onDestroy(() => {
      this.queueRequest?.unsubscribe();
      this.previewRequests.unsubscribe();
    });
  }

  load(query: ReviewQueueQuery): void {
    if (query.status !== this.queryState().status) {
      this.itemsState.set([]);
      this.totalState.set(0);
    }
    this.queryState.set(query);
    this.refresh();
  }

  refresh(): void {
    const { status, page, pageSize } = this.queryState();
    const offset = (page - 1) * pageSize;
    this.queueRequest?.unsubscribe();
    this.loadingState.set(true);
    this.errorState.set(null);
    this.queueRequest = this.api
      .listReviewQueue(status, pageSize, offset)
      .subscribe({
        next: (response) => {
          this.itemsState.set(response.items);
          this.itemsOffsetState.set(offset);
          this.totalState.set(response.total);
          this.loadingState.set(false);
        },
        error: (error: unknown) => {
          this.itemsState.set([]);
          this.loadingState.set(false);
          this.errorState.set(toApiError(error).message);
        },
      });
  }

  preview(item: ReviewQueueItem): NarrativePreview {
    return this.previewsState()[item.analysis_version] ?? CLOSED_PREVIEW;
  }

  /** Abre o relato inteiro na própria lista; o texto é buscado só na primeira vez. */
  togglePreview(item: ReviewQueueItem): void {
    const current = this.preview(item);
    if (current.loading) {
      return;
    }
    if (current.expanded || current.narrative !== null) {
      this.setPreview(item, { ...current, expanded: !current.expanded });
      return;
    }

    this.setPreview(item, { ...CLOSED_PREVIEW, loading: true });
    this.previewRequests.add(
      this.api.getIncident(item.report_id).subscribe({
        next: (incident) => {
          const narrative =
            incident.narratives.find(
              (candidate) =>
                candidate.narrative_version === item.narrative_version,
            )?.narrative ?? null;
          this.setPreview(item, {
            expanded: narrative !== null,
            loading: false,
            narrative,
            error:
              narrative === null
                ? 'O texto desta versão do relato não foi encontrado.'
                : null,
          });
        },
        error: (error: unknown) => {
          this.setPreview(item, {
            ...CLOSED_PREVIEW,
            error: toApiError(error).message,
          });
        },
      }),
    );
  }

  private setPreview(item: ReviewQueueItem, preview: NarrativePreview): void {
    this.previewsState.update((current) => ({
      ...current,
      [item.analysis_version]: preview,
    }));
  }
}
