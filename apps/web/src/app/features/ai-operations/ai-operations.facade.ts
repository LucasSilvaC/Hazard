import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';
import { Subscription } from 'rxjs';
import { HazardApiClient, toApiError } from '../../core/api';
import { AiOperationsResponse } from '../../core/contracts';

@Injectable()
export class AiOperationsFacade {
  private readonly api = inject(HazardApiClient);
  private readonly destroyRef = inject(DestroyRef);
  private request: Subscription | null = null;
  private readonly profileState = signal('');
  private readonly dataState = signal<AiOperationsResponse | null>(null);
  private readonly loadingState = signal(false);
  private readonly errorState = signal<string | null>(null);
  private readonly loadedAtState = signal<Date | null>(null);

  readonly profileId = this.profileState.asReadonly();
  readonly data = this.dataState.asReadonly();
  readonly loading = this.loadingState.asReadonly();
  readonly error = this.errorState.asReadonly();
  readonly loadedAt = this.loadedAtState.asReadonly();
  readonly profiles = computed(() => this.data()?.available_profiles ?? []);
  readonly overrunBudgets = computed(
    () => this.data()?.budgets.filter((budget) => budget.overrun) ?? [],
  );
  readonly remaining = computed(
    () => this.data()?.budgets.reduce((sum, budget) => sum + budget.remaining, 0) ?? 0,
  );
  readonly isEmpty = computed(() => {
    const current = this.data();
    return (
      current !== null &&
      current.budgets.length === 0 &&
      current.inference_summary.total_calls === 0 &&
      current.inference_summary.cache_entries === 0 &&
      current.job_reliability.total_jobs === 0 &&
      current.engine_versions.length === 0
    );
  });

  constructor() {
    this.destroyRef.onDestroy(() => this.request?.unsubscribe());
  }

  setProfile(profileId: string): void {
    this.profileState.set(profileId);
    this.load();
  }

  load(): void {
    this.request?.unsubscribe();
    this.loadingState.set(true);
    this.errorState.set(null);
    this.request = this.api.getAiOperations(this.profileId()).subscribe({
      next: (response) => {
        this.dataState.set(response);
        this.loadingState.set(false);
        this.loadedAtState.set(new Date());
      },
      error: (error: unknown) => {
        this.loadingState.set(false);
        this.errorState.set(toApiError(error).message);
      },
    });
  }
}
