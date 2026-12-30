import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';
import { Subscription } from 'rxjs';
import { HazardApiClient, toApiError } from '../../core/api';
import { OverviewResponse, OverviewWindowDays } from '../../core/contracts';

@Injectable()
export class OverviewFacade {
  private readonly api = inject(HazardApiClient);
  private readonly destroyRef = inject(DestroyRef);

  private overviewRequest: Subscription | null = null;

  private readonly windowDaysState = signal<OverviewWindowDays>(30);
  private readonly dataState = signal<OverviewResponse | null>(null);
  private readonly loadingState = signal<boolean>(false);
  private readonly errorState = signal<string | null>(null);
  private readonly lastLoadedAtState = signal<Date | null>(null);

  readonly windowDays = this.windowDaysState.asReadonly();
  readonly data = this.dataState.asReadonly();
  readonly loading = this.loadingState.asReadonly();
  readonly error = this.errorState.asReadonly();
  readonly lastLoadedAt = this.lastLoadedAtState.asReadonly();

  readonly isEmpty = computed<boolean>(() => {
    const current = this.dataState();
    if (current === null) {
      return false;
    }
    const { totals } = current;
    return (
      totals.total_reports === 0 &&
      totals.total_analyses === 0 &&
      totals.active_jobs_count === 0 &&
      totals.failed_jobs_count === 0
    );
  });

  readonly reviewRequiredRate = computed<number | null>(() => {
    const current = this.dataState();
    if (current === null || current.totals.total_analyses <= 0) {
      return null;
    }
    return (
      current.totals.review_required_analyses / current.totals.total_analyses
    );
  });

  readonly totalHumanReviews = computed<number>(() => {
    const current = this.dataState();
    if (current === null) {
      return 0;
    }
    const { review_decisions } = current;
    return (
      review_decisions.approved +
      review_decisions.corrected +
      review_decisions.rejected
    );
  });

  readonly hasDailyActivity = computed<boolean>(() => {
    const current = this.dataState();
    if (current === null) {
      return false;
    }
    return current.daily_series.some(
      (point) =>
        point.jobs_created > 0 ||
        point.completed_analyses > 0 ||
        point.review_required_analyses > 0 ||
        point.human_reviews > 0,
    );
  });

  readonly hasTaxonomyActivity = computed<boolean>(() => {
    const current = this.dataState();
    if (current === null) {
      return false;
    }
    return current.taxonomy_distribution.some(
      (item) => item.engine_count > 0 || item.human_corrected_count > 0,
    );
  });

  readonly hasReviewDecisions = computed<boolean>(
    () => this.totalHumanReviews() > 0,
  );

  constructor() {
    this.destroyRef.onDestroy(() => {
      this.overviewRequest?.unsubscribe();
    });
  }

  load(): void {
    this.fetchOverview(this.windowDaysState());
  }

  setWindowDays(days: OverviewWindowDays): void {
    if (
      this.windowDaysState() === days &&
      this.errorState() === null &&
      this.dataState() !== null
    ) {
      return;
    }
    this.windowDaysState.set(days);
    this.fetchOverview(days);
  }

  refresh(): void {
    this.fetchOverview(this.windowDaysState());
  }

  private fetchOverview(days: OverviewWindowDays): void {
    this.overviewRequest?.unsubscribe();
    this.loadingState.set(true);
    this.errorState.set(null);

    this.overviewRequest = this.api.getOverview(days).subscribe({
      next: (response) => {
        this.dataState.set(response);
        this.loadingState.set(false);
        this.errorState.set(null);
        this.lastLoadedAtState.set(new Date());
      },
      error: (error: unknown) => {
        this.loadingState.set(false);
        this.errorState.set(toApiError(error).message);
      },
    });
  }
}
