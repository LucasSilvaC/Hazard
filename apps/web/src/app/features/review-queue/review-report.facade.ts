import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';
import { Subscription } from 'rxjs';
import { HazardApiClient, toApiError } from '../../core/api';
import {
  CreateHumanReviewRequest,
  HumanReview,
  IncidentDetail,
  NarrativeDetail,
  PublishedAnalysisDetail,
} from '../../core/contracts';
import { EngineFindings, buildEngineFindings } from './engine-findings';
import {
  NEIGHBOR_WINDOW,
  ReviewNeighbors,
  ReviewQueuePosition,
  neighborOffset,
  resolveNeighbors,
} from './review-queue-query';

interface ReportKey {
  readonly reportId: string;
  readonly analysisVersion: string;
}

@Injectable()
export class ReviewReportFacade {
  private readonly api = inject(HazardApiClient);

  private detailRequest: Subscription | null = null;
  private neighborsRequest: Subscription | null = null;
  private submitRequest: Subscription | null = null;

  private readonly keyState = signal<ReportKey | null>(null);
  private readonly contextState = signal<ReviewQueuePosition | null>(null);
  private readonly incidentState = signal<IncidentDetail | null>(null);
  private readonly loadingState = signal(false);
  private readonly errorState = signal<string | null>(null);
  private readonly neighborsState = signal<ReviewNeighbors | null>(null);
  private readonly submittingState = signal(false);
  private readonly submitErrorState = signal<string | null>(null);
  private readonly lastSubmittedReviewState = signal<HumanReview | null>(null);

  readonly incident = this.incidentState.asReadonly();
  readonly loading = this.loadingState.asReadonly();
  readonly error = this.errorState.asReadonly();
  readonly neighbors = this.neighborsState.asReadonly();
  readonly submitting = this.submittingState.asReadonly();
  readonly submitError = this.submitErrorState.asReadonly();
  readonly lastSubmittedReview = this.lastSubmittedReviewState.asReadonly();

  readonly analysis = computed<PublishedAnalysisDetail | null>(
    () =>
      this.incidentState()?.analyses.find(
        (analysis) =>
          analysis.analysis_version === this.keyState()?.analysisVersion,
      ) ?? null,
  );

  readonly narrative = computed<NarrativeDetail | null>(
    () =>
      this.incidentState()?.narratives.find(
        (narrative) =>
          narrative.narrative_version === this.analysis()?.narrative_version,
      ) ?? null,
  );

  readonly findings = computed<EngineFindings | null>(() => {
    const analysis = this.analysis();
    return analysis === null
      ? null
      : buildEngineFindings(analysis.result, this.narrative()?.narrative ?? '');
  });

  constructor() {
    inject(DestroyRef).onDestroy(() => {
      this.detailRequest?.unsubscribe();
      this.neighborsRequest?.unsubscribe();
      this.submitRequest?.unsubscribe();
    });
  }

  load(
    reportId: string,
    analysisVersion: string,
    context: ReviewQueuePosition | null,
  ): void {
    this.submitRequest?.unsubscribe();
    this.keyState.set({ reportId, analysisVersion });
    this.contextState.set(context);
    this.incidentState.set(null);
    this.neighborsState.set(null);
    this.submittingState.set(false);
    this.submitErrorState.set(null);
    this.lastSubmittedReviewState.set(null);
    this.reload();
  }

  reload(): void {
    this.loadDetail();
    this.loadNeighbors();
  }

  submitReview(payload: CreateHumanReviewRequest): void {
    const key = this.keyState();
    if (key === null || this.submittingState()) {
      return;
    }
    this.submittingState.set(true);
    this.submitErrorState.set(null);
    this.lastSubmittedReviewState.set(null);

    this.submitRequest = this.api
      .createHumanReview(key.reportId, key.analysisVersion, payload)
      .subscribe({
        next: (review) => {
          this.submittingState.set(false);
          this.lastSubmittedReviewState.set(review);
          this.reload();
        },
        error: (error: unknown) => {
          this.submittingState.set(false);
          this.submitErrorState.set(toApiError(error).message);
        },
      });
  }

  private loadDetail(): void {
    const key = this.keyState();
    if (key === null) {
      return;
    }
    this.detailRequest?.unsubscribe();
    this.loadingState.set(true);
    this.errorState.set(null);
    this.detailRequest = this.api.getIncident(key.reportId).subscribe({
      next: (incident) => {
        this.incidentState.set(incident);
        this.loadingState.set(false);
      },
      error: (error: unknown) => {
        this.loadingState.set(false);
        this.errorState.set(toApiError(error).message);
      },
    });
  }

  /** Falhar aqui só esconde anterior/próximo; o relatório continua legível. */
  private loadNeighbors(): void {
    const key = this.keyState();
    const context = this.contextState();
    this.neighborsRequest?.unsubscribe();
    if (key === null || context === null) {
      return;
    }
    const offset = neighborOffset(context.position);
    this.neighborsRequest = this.api
      .listReviewQueue(context.status, NEIGHBOR_WINDOW, offset)
      .subscribe({
        next: (response) => {
          this.neighborsState.set(
            resolveNeighbors(
              response.items,
              offset,
              response.total,
              context.position,
              key.analysisVersion,
            ),
          );
        },
        error: () => this.neighborsState.set(null),
      });
  }
}
