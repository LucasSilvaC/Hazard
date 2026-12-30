import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';
import { Subscription } from 'rxjs';
import { HazardApiClient, toApiError } from '../../core/api';
import {
  CreateHumanReviewRequest,
  Evidence,
  HumanReview,
  IncidentDetail,
  NarrativeDetail,
  PublishedAnalysisDetail,
  ReviewQueueItem,
  ReviewQueueStatusFilter,
} from '../../core/contracts';

@Injectable()
export class ReviewQueueFacade {
  private readonly api = inject(HazardApiClient);
  private readonly destroyRef = inject(DestroyRef);

  private queueRequest: Subscription | null = null;
  private detailRequest: Subscription | null = null;
  private submitRequest: Subscription | null = null;

  private readonly statusFilterState =
    signal<ReviewQueueStatusFilter>('pending');
  private readonly itemsState = signal<readonly ReviewQueueItem[]>([]);
  private readonly totalState = signal<number>(0);
  private readonly loadingState = signal<boolean>(false);
  private readonly errorState = signal<string | null>(null);
  private readonly selectedAnalysisVersionState = signal<string | null>(null);
  private readonly selectedIncidentState = signal<IncidentDetail | null>(null);
  private readonly detailLoadingState = signal<boolean>(false);
  private readonly detailErrorState = signal<string | null>(null);
  private readonly activeQuoteState = signal<string | null>(null);
  private readonly submittingState = signal<boolean>(false);
  private readonly submitErrorState = signal<string | null>(null);
  private readonly lastSubmittedReviewState = signal<HumanReview | null>(null);

  readonly statusFilter = this.statusFilterState.asReadonly();
  readonly items = this.itemsState.asReadonly();
  readonly total = this.totalState.asReadonly();
  readonly loading = this.loadingState.asReadonly();
  readonly error = this.errorState.asReadonly();
  readonly selectedAnalysisVersion =
    this.selectedAnalysisVersionState.asReadonly();
  readonly selectedIncident = this.selectedIncidentState.asReadonly();
  readonly detailLoading = this.detailLoadingState.asReadonly();
  readonly detailError = this.detailErrorState.asReadonly();
  readonly activeQuote = this.activeQuoteState.asReadonly();
  readonly submitting = this.submittingState.asReadonly();
  readonly submitError = this.submitErrorState.asReadonly();
  readonly lastSubmittedReview = this.lastSubmittedReviewState.asReadonly();

  readonly selectedQueueItem = computed<ReviewQueueItem | null>(() => {
    const analysisVersion = this.selectedAnalysisVersionState();
    if (analysisVersion === null) {
      return null;
    }
    return (
      this.itemsState().find(
        (item) => item.analysis_version === analysisVersion,
      ) ?? null
    );
  });

  readonly selectedAnalysis = computed<PublishedAnalysisDetail | null>(() => {
    const incident = this.selectedIncidentState();
    const analysisVersion = this.selectedAnalysisVersionState();
    if (incident === null || analysisVersion === null) {
      return null;
    }
    return (
      incident.analyses.find(
        (analysis) => analysis.analysis_version === analysisVersion,
      ) ?? null
    );
  });

  readonly selectedNarrative = computed<NarrativeDetail | null>(() => {
    const incident = this.selectedIncidentState();
    const analysis = this.selectedAnalysis();
    if (incident === null || analysis === null) {
      return null;
    }
    return (
      incident.narratives.find(
        (narrative) =>
          narrative.narrative_version === analysis.narrative_version,
      ) ?? null
    );
  });

  readonly evidences = computed<readonly Evidence[]>(() => {
    const published = this.selectedAnalysis()?.result.published ?? null;
    if (published === null) {
      return [];
    }
    const collected: Evidence[] = [];
    if (published.classification !== null) {
      collected.push(...published.classification.evidence);
    }
    for (const factor of published.factors) {
      collected.push(...factor.evidence);
    }
    return collected;
  });

  constructor() {
    this.destroyRef.onDestroy(() => {
      this.queueRequest?.unsubscribe();
      this.detailRequest?.unsubscribe();
      this.submitRequest?.unsubscribe();
    });
  }

  loadQueue(preferredAnalysisVersion?: string | null): void {
    const normalizedPreferred =
      preferredAnalysisVersion !== undefined &&
      preferredAnalysisVersion !== null &&
      preferredAnalysisVersion.trim().length > 0
        ? preferredAnalysisVersion.trim()
        : null;

    this.fetchQueue(
      this.statusFilterState(),
      normalizedPreferred,
      normalizedPreferred !== null && this.statusFilterState() !== 'all',
      false,
    );
  }

  refresh(): void {
    this.fetchQueue(this.statusFilterState(), null, false, false);
  }

  setStatusFilter(status: ReviewQueueStatusFilter): void {
    if (this.statusFilterState() === status && !this.errorState()) {
      return;
    }
    this.statusFilterState.set(status);
    this.lastSubmittedReviewState.set(null);
    this.submitErrorState.set(null);
    this.fetchQueue(status, null, false, false);
  }

  selectItem(item: ReviewQueueItem): void {
    this.selectedAnalysisVersionState.set(item.analysis_version);
    this.activeQuoteState.set(null);
    this.submitErrorState.set(null);
    this.lastSubmittedReviewState.set(null);
    this.loadIncidentDetail(item.report_id);
  }

  retryLoadDetail(): void {
    const reportId =
      this.selectedQueueItem()?.report_id ??
      this.selectedIncidentState()?.report_id ??
      null;
    if (reportId !== null) {
      this.loadIncidentDetail(reportId);
    }
  }

  toggleActiveQuote(quote: string): void {
    this.activeQuoteState.update((current) =>
      current === quote ? null : quote,
    );
  }

  submitReview(payload: CreateHumanReviewRequest): void {
    if (this.submittingState()) {
      return;
    }

    const analysisVersion = this.selectedAnalysisVersionState();
    const reportId =
      this.selectedIncidentState()?.report_id ??
      this.selectedQueueItem()?.report_id ??
      null;

    if (analysisVersion === null || reportId === null) {
      return;
    }

    this.submitRequest?.unsubscribe();
    this.submittingState.set(true);
    this.submitErrorState.set(null);
    this.lastSubmittedReviewState.set(null);

    this.submitRequest = this.api
      .createHumanReview(reportId, analysisVersion, payload)
      .subscribe({
        next: (review) => {
          this.submittingState.set(false);
          this.submitErrorState.set(null);
          this.lastSubmittedReviewState.set(review);
          this.loadIncidentDetail(reportId);
          this.fetchQueue(this.statusFilterState(), null, false, true);
        },
        error: (error: unknown) => {
          this.submittingState.set(false);
          this.submitErrorState.set(toApiError(error).message);
        },
      });
  }

  private fetchQueue(
    status: ReviewQueueStatusFilter,
    preferredAnalysisVersion: string | null,
    allowFallbackToAll: boolean,
    preserveCurrentSelection: boolean,
  ): void {
    this.queueRequest?.unsubscribe();
    this.loadingState.set(true);
    this.errorState.set(null);

    const limit = preferredAnalysisVersion !== null ? 100 : undefined;
    this.queueRequest = this.api.listReviewQueue(status, limit).subscribe({
      next: (response) => {
        if (preferredAnalysisVersion !== null) {
          const preferredItem = response.items.find(
            (item) => item.analysis_version === preferredAnalysisVersion,
          );
          if (preferredItem === undefined && allowFallbackToAll) {
            this.statusFilterState.set('all');
            this.fetchQueue('all', preferredAnalysisVersion, false, false);
            return;
          }
        }

        this.itemsState.set(response.items);
        this.totalState.set(response.total);
        this.loadingState.set(false);
        this.errorState.set(null);

        if (preserveCurrentSelection) {
          return;
        }

        if (preferredAnalysisVersion !== null) {
          const preferredItem = response.items.find(
            (item) => item.analysis_version === preferredAnalysisVersion,
          );
          if (preferredItem !== undefined) {
            this.selectItem(preferredItem);
            return;
          }
        }

        const currentVersion = this.selectedAnalysisVersionState();
        if (currentVersion !== null) {
          const existingItem = response.items.find(
            (item) => item.analysis_version === currentVersion,
          );
          if (existingItem !== undefined) {
            const loadedIncident = this.selectedIncidentState();
            if (
              loadedIncident === null ||
              loadedIncident.report_id !== existingItem.report_id
            ) {
              this.loadIncidentDetail(existingItem.report_id);
            }
            return;
          }
        }

        const firstItem = response.items[0];
        if (firstItem !== undefined) {
          this.selectItem(firstItem);
          return;
        }

        this.selectedAnalysisVersionState.set(null);
        this.selectedIncidentState.set(null);
        this.detailErrorState.set(null);
        this.activeQuoteState.set(null);
      },
      error: (error: unknown) => {
        this.loadingState.set(false);
        this.errorState.set(toApiError(error).message);
      },
    });
  }

  private loadIncidentDetail(reportId: string): void {
    this.detailRequest?.unsubscribe();
    this.detailLoadingState.set(true);
    this.detailErrorState.set(null);

    this.detailRequest = this.api.getIncident(reportId).subscribe({
      next: (incident) => {
        this.selectedIncidentState.set(incident);
        this.detailLoadingState.set(false);
        this.detailErrorState.set(null);
      },
      error: (error: unknown) => {
        this.detailLoadingState.set(false);
        this.detailErrorState.set(toApiError(error).message);
      },
    });
  }
}
