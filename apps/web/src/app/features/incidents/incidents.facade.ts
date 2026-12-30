import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';
import { Subscription, firstValueFrom } from 'rxjs';
import {
  ASRSImportRequest,
  AnalysisProfile,
  IncidentAnalysisStatusFilter,
  IncidentListFilters,
  IncidentReviewStateFilter,
  IncidentSummary,
  Job,
  JobState,
} from '../../core/contracts';
import { HazardApiClient, computeUtf8Sha256, toApiError } from '../../core/api';

export interface IncidentFiltersState {
  readonly q: string;
  readonly job_state: JobState | '';
  readonly analysis_status: IncidentAnalysisStatusFilter | '';
  readonly review_state: IncidentReviewStateFilter;
}

export interface ImportAndScheduleInput {
  readonly acn: string;
  readonly sourceRevision: string;
  readonly reportId: string;
  readonly groupId: string;
  readonly narrativeVersion: string;
  readonly narrative: string;
  readonly profileId: string | null;
}

const DEFAULT_FILTERS: IncidentFiltersState = {
  q: '',
  job_state: '',
  analysis_status: '',
  review_state: 'all',
};

const JOB_POLL_INTERVAL_MS = 1500;
const MAX_JOB_POLLS = 40;

function isTerminalJobState(state: JobState): boolean {
  return state === 'succeeded' || state === 'failed';
}

@Injectable()
export class IncidentsFacade {
  private readonly api = inject(HazardApiClient);
  private readonly destroyRef = inject(DestroyRef);

  private incidentsSub: Subscription | null = null;
  private profilesSub: Subscription | null = null;
  private pollSub: Subscription | null = null;
  private pollTimerId: ReturnType<typeof setInterval> | null = null;
  private pollCount = 0;
  private pollInFlight = false;
  private destroyed = false;

  private readonly incidentsState = signal<readonly IncidentSummary[]>([]);
  private readonly totalState = signal<number>(0);
  private readonly loadingState = signal<boolean>(false);
  private readonly errorState = signal<string | null>(null);
  private readonly filtersState = signal<IncidentFiltersState>(DEFAULT_FILTERS);

  private readonly profilesState = signal<readonly AnalysisProfile[]>([]);
  private readonly profilesLoadingState = signal<boolean>(false);

  private readonly importingState = signal<boolean>(false);
  private readonly importErrorState = signal<string | null>(null);
  private readonly activeJobState = signal<Job | null>(null);
  private readonly pollingState = signal<boolean>(false);
  private readonly importedReportIdState = signal<string | null>(null);

  readonly incidents = this.incidentsState.asReadonly();
  readonly total = this.totalState.asReadonly();
  readonly loading = this.loadingState.asReadonly();
  readonly error = this.errorState.asReadonly();
  readonly filters = this.filtersState.asReadonly();

  readonly profiles = this.profilesState.asReadonly();
  readonly profilesLoading = this.profilesLoadingState.asReadonly();

  readonly importing = this.importingState.asReadonly();
  readonly importError = this.importErrorState.asReadonly();
  readonly activeJob = this.activeJobState.asReadonly();
  readonly polling = this.pollingState.asReadonly();
  readonly importedReportId = this.importedReportIdState.asReadonly();

  readonly hasActiveFilters = computed(() => {
    const current = this.filtersState();
    return (
      current.q.trim().length > 0 ||
      current.job_state !== '' ||
      current.analysis_status !== '' ||
      current.review_state !== 'all'
    );
  });

  readonly awaitingReviewCount = computed(
    () =>
      this.incidentsState().filter(
        (item) =>
          item.latest_analysis_version !== null && item.review_count === 0,
      ).length,
  );

  readonly completedCount = computed(
    () =>
      this.incidentsState().filter(
        (item) => item.latest_analysis_status === 'completed',
      ).length,
  );

  readonly inProgressCount = computed(
    () =>
      this.incidentsState().filter(
        (item) =>
          item.latest_job_state === 'queued' ||
          item.latest_job_state === 'running',
      ).length,
  );

  constructor() {
    this.destroyRef.onDestroy(() => {
      this.destroyed = true;
      this.incidentsSub?.unsubscribe();
      this.profilesSub?.unsubscribe();
      this.stopPolling();
    });
  }

  loadIncidents(): void {
    this.incidentsSub?.unsubscribe();
    this.loadingState.set(true);
    this.errorState.set(null);

    const requestFilters = this.toApiFilters(this.filtersState());

    this.incidentsSub = this.api.listIncidents(requestFilters).subscribe({
      next: (response) => {
        if (this.destroyed) {
          return;
        }
        this.incidentsState.set(response.items);
        this.totalState.set(response.total);
        this.loadingState.set(false);
      },
      error: (error: unknown) => {
        if (this.destroyed) {
          return;
        }
        this.errorState.set(toApiError(error).message);
        this.loadingState.set(false);
      },
    });
  }

  updateFilters(patch: Partial<IncidentFiltersState>): void {
    this.filtersState.update((current) => ({
      ...current,
      ...patch,
    }));
    this.loadIncidents();
  }

  resetFilters(): void {
    this.filtersState.set(DEFAULT_FILTERS);
    this.loadIncidents();
  }

  loadProfiles(): void {
    this.profilesSub?.unsubscribe();
    this.profilesLoadingState.set(true);

    this.profilesSub = this.api.listProfiles().subscribe({
      next: (profiles) => {
        if (this.destroyed) {
          return;
        }
        this.profilesState.set(profiles);
        this.profilesLoadingState.set(false);
      },
      error: () => {
        if (this.destroyed) {
          return;
        }
        this.profilesLoadingState.set(false);
      },
    });
  }

  resetImportState(): void {
    this.stopPolling();
    this.importingState.set(false);
    this.importErrorState.set(null);
    this.activeJobState.set(null);
    this.importedReportIdState.set(null);
  }

  stopPolling(): void {
    if (this.pollTimerId !== null) {
      clearInterval(this.pollTimerId);
      this.pollTimerId = null;
    }
    this.pollSub?.unsubscribe();
    this.pollSub = null;
    this.pollInFlight = false;
    this.pollCount = 0;
    this.pollingState.set(false);
  }

  async importAndSchedule(input: ImportAndScheduleInput): Promise<boolean> {
    this.stopPolling();
    this.importingState.set(true);
    this.importErrorState.set(null);
    this.activeJobState.set(null);
    this.importedReportIdState.set(null);

    try {
      const narrativeSha256 = await computeUtf8Sha256(input.narrative);
      if (this.destroyed) {
        return false;
      }

      const payload: ASRSImportRequest = {
        acn: input.acn.trim(),
        source_revision: input.sourceRevision.trim(),
        input: {
          schema_version: 'analysis-input.v1',
          report_id: input.reportId.trim(),
          group_id: input.groupId.trim(),
          narrative_version: input.narrativeVersion.trim(),
          narrative_sha256: narrativeSha256,
          narrative: input.narrative,
        },
      };

      const imported = await firstValueFrom(this.api.importAsrs(payload));
      if (this.destroyed) {
        return false;
      }

      this.importedReportIdState.set(imported.report_id);

      const selectedProfile =
        input.profileId !== null && input.profileId.trim().length > 0
          ? input.profileId.trim()
          : null;

      if (selectedProfile === null) {
        this.importingState.set(false);
        this.loadIncidents();
        return true;
      }

      const job = await firstValueFrom(
        this.api.scheduleAnalysis(imported.report_id, {
          narrative_version: imported.narrative_version,
          profile_id: selectedProfile,
        }),
      );
      if (this.destroyed) {
        return false;
      }

      this.activeJobState.set(job);
      this.importingState.set(false);
      this.loadIncidents();

      if (!isTerminalJobState(job.state)) {
        this.startJobPolling(job.job_id);
      }

      return true;
    } catch (error: unknown) {
      if (!this.destroyed) {
        this.importErrorState.set(toApiError(error).message);
        this.importingState.set(false);
      }
      return false;
    }
  }

  private startJobPolling(jobId: string): void {
    this.stopPolling();
    this.pollingState.set(true);
    this.pollCount = 0;

    this.pollTimerId = setInterval(() => {
      if (this.destroyed) {
        this.stopPolling();
        return;
      }
      if (this.pollInFlight) {
        return;
      }
      if (this.pollCount >= MAX_JOB_POLLS) {
        this.stopPolling();
        this.loadIncidents();
        return;
      }

      this.pollCount += 1;
      this.pollInFlight = true;

      this.pollSub = this.api.getJob(jobId).subscribe({
        next: (updatedJob) => {
          this.pollInFlight = false;
          if (this.destroyed) {
            return;
          }
          this.activeJobState.set(updatedJob);
          if (isTerminalJobState(updatedJob.state)) {
            this.stopPolling();
            this.loadIncidents();
          } else if (this.pollCount >= MAX_JOB_POLLS) {
            this.stopPolling();
            this.loadIncidents();
          }
        },
        error: (error: unknown) => {
          this.pollInFlight = false;
          if (this.destroyed) {
            return;
          }
          this.importErrorState.set(toApiError(error).message);
          this.stopPolling();
        },
      });
    }, JOB_POLL_INTERVAL_MS);
  }

  private toApiFilters(state: IncidentFiltersState): IncidentListFilters {
    const q = state.q.trim();
    return {
      ...(q.length > 0 ? { q } : {}),
      ...(state.job_state !== '' ? { job_state: state.job_state } : {}),
      ...(state.analysis_status !== ''
        ? { analysis_status: state.analysis_status }
        : {}),
      ...(state.review_state !== 'all'
        ? { review_state: state.review_state }
        : {}),
    };
  }
}
