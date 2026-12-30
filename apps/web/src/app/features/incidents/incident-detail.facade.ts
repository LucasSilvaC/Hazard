import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';
import { Subscription, firstValueFrom } from 'rxjs';
import {
  AnalysisProfile,
  Evidence,
  IncidentDetail,
  Job,
  JobState,
  NarrativeDetail,
  PublishedAnalysisDetail,
} from '../../core/contracts';
import { HazardApiClient, toApiError } from '../../core/api';

const JOB_POLL_INTERVAL_MS = 1500;
const MAX_JOB_POLLS = 40;

function isTerminalJobState(state: JobState): boolean {
  return state === 'succeeded' || state === 'failed';
}

@Injectable()
export class IncidentDetailFacade {
  private readonly api = inject(HazardApiClient);
  private readonly destroyRef = inject(DestroyRef);

  private detailSub: Subscription | null = null;
  private profilesSub: Subscription | null = null;
  private pollSub: Subscription | null = null;
  private pollTimerId: ReturnType<typeof setInterval> | null = null;
  private pollCount = 0;
  private pollInFlight = false;
  private currentReportId: string | null = null;
  private destroyed = false;

  private readonly incidentState = signal<IncidentDetail | null>(null);
  private readonly loadingState = signal<boolean>(false);
  private readonly errorState = signal<string | null>(null);

  private readonly profilesState = signal<readonly AnalysisProfile[]>([]);
  private readonly profilesLoadingState = signal<boolean>(false);

  private readonly selectedNarrativeVersionState = signal<string | null>(null);
  private readonly selectedAnalysisVersionState = signal<string | null>(null);
  private readonly activeQuoteState = signal<string | null>(null);

  private readonly schedulingState = signal<boolean>(false);
  private readonly scheduleErrorState = signal<string | null>(null);
  private readonly activeJobState = signal<Job | null>(null);
  private readonly pollingState = signal<boolean>(false);

  readonly incident = this.incidentState.asReadonly();
  readonly loading = this.loadingState.asReadonly();
  readonly error = this.errorState.asReadonly();

  readonly profiles = this.profilesState.asReadonly();
  readonly profilesLoading = this.profilesLoadingState.asReadonly();

  readonly selectedNarrativeVersion =
    this.selectedNarrativeVersionState.asReadonly();
  readonly selectedAnalysisVersion =
    this.selectedAnalysisVersionState.asReadonly();
  readonly activeQuote = this.activeQuoteState.asReadonly();

  readonly scheduling = this.schedulingState.asReadonly();
  readonly scheduleError = this.scheduleErrorState.asReadonly();
  readonly activeJob = this.activeJobState.asReadonly();
  readonly polling = this.pollingState.asReadonly();

  readonly selectedNarrative = computed<NarrativeDetail | null>(() => {
    const detail = this.incidentState();
    if (detail === null || detail.narratives.length === 0) {
      return null;
    }
    const version = this.selectedNarrativeVersionState();
    if (version !== null) {
      const matched = detail.narratives.find(
        (item) => item.narrative_version === version,
      );
      if (matched !== undefined) {
        return matched;
      }
    }
    return detail.narratives[0] ?? null;
  });

  readonly selectedAnalysis = computed<PublishedAnalysisDetail | null>(() => {
    const detail = this.incidentState();
    if (detail === null || detail.analyses.length === 0) {
      return null;
    }
    const version = this.selectedAnalysisVersionState();
    if (version !== null) {
      const matched = detail.analyses.find(
        (item) => item.analysis_version === version,
      );
      if (matched !== undefined) {
        return matched;
      }
    }
    return detail.analyses[0] ?? null;
  });

  readonly allEvidences = computed<readonly Evidence[]>(() => {
    const analysis = this.selectedAnalysis();
    const published = analysis?.result.published;
    if (published === null || published === undefined) {
      return [];
    }

    const items: Evidence[] = [];
    if (published.classification !== null) {
      for (const evidence of published.classification.evidence) {
        items.push(evidence);
      }
    }
    for (const factor of published.factors) {
      for (const evidence of factor.evidence) {
        items.push(evidence);
      }
    }
    return items;
  });

  constructor() {
    this.destroyRef.onDestroy(() => {
      this.destroyed = true;
      this.detailSub?.unsubscribe();
      this.profilesSub?.unsubscribe();
      this.stopPolling();
    });
  }

  load(reportId: string): void {
    const isNewReport = this.currentReportId !== reportId;
    this.currentReportId = reportId;
    this.detailSub?.unsubscribe();

    if (isNewReport) {
      this.stopPolling();
      this.activeJobState.set(null);
      this.scheduleErrorState.set(null);
      this.activeQuoteState.set(null);
      this.selectedNarrativeVersionState.set(null);
      this.selectedAnalysisVersionState.set(null);
    }

    this.loadingState.set(true);
    this.errorState.set(null);

    this.detailSub = this.api.getIncident(reportId).subscribe({
      next: (detail) => {
        if (this.destroyed) {
          return;
        }
        this.incidentState.set(detail);
        this.syncSelections(detail, isNewReport);
        this.loadingState.set(false);
      },
      error: (error: unknown) => {
        if (this.destroyed) {
          return;
        }
        if (isNewReport) {
          this.incidentState.set(null);
        }
        this.errorState.set(toApiError(error).message);
        this.loadingState.set(false);
      },
    });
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

  selectNarrativeVersion(version: string): void {
    this.selectedNarrativeVersionState.set(version);
    this.activeQuoteState.set(null);
  }

  selectAnalysisVersion(version: string): void {
    this.selectedAnalysisVersionState.set(version);
    this.activeQuoteState.set(null);

    const detail = this.incidentState();
    const matchedAnalysis = detail?.analyses.find(
      (item) => item.analysis_version === version,
    );
    if (matchedAnalysis !== undefined && detail !== null) {
      const hasNarrative = detail.narratives.some(
        (n) => n.narrative_version === matchedAnalysis.narrative_version,
      );
      if (hasNarrative) {
        this.selectedNarrativeVersionState.set(
          matchedAnalysis.narrative_version,
        );
      }
    }
  }

  toggleActiveQuote(quote: string): void {
    this.activeQuoteState.update((current) =>
      current === quote ? null : quote,
    );
  }

  clearActiveQuote(): void {
    this.activeQuoteState.set(null);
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

  async scheduleAnalysis(
    narrativeVersion: string,
    profileId: string,
  ): Promise<boolean> {
    const reportId = this.incidentState()?.report_id ?? this.currentReportId;
    if (reportId === null || reportId.trim().length === 0) {
      return false;
    }

    this.stopPolling();
    this.schedulingState.set(true);
    this.scheduleErrorState.set(null);

    try {
      const job = await firstValueFrom(
        this.api.scheduleAnalysis(reportId, {
          narrative_version: narrativeVersion,
          profile_id: profileId,
        }),
      );
      if (this.destroyed) {
        return false;
      }

      this.activeJobState.set(job);
      this.schedulingState.set(false);

      if (isTerminalJobState(job.state)) {
        this.load(reportId);
      } else {
        this.startJobPolling(reportId, job.job_id);
      }
      return true;
    } catch (error: unknown) {
      if (!this.destroyed) {
        this.scheduleErrorState.set(toApiError(error).message);
        this.schedulingState.set(false);
      }
      return false;
    }
  }

  private startJobPolling(reportId: string, jobId: string): void {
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
        this.load(reportId);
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
            this.load(reportId);
          } else if (this.pollCount >= MAX_JOB_POLLS) {
            this.stopPolling();
            this.load(reportId);
          }
        },
        error: (error: unknown) => {
          this.pollInFlight = false;
          if (this.destroyed) {
            return;
          }
          this.scheduleErrorState.set(toApiError(error).message);
          this.stopPolling();
        },
      });
    }, JOB_POLL_INTERVAL_MS);
  }

  private syncSelections(detail: IncidentDetail, isNewReport: boolean): void {
    const currentAnalysisVersion = this.selectedAnalysisVersionState();
    const analysisExists =
      !isNewReport &&
      currentAnalysisVersion !== null &&
      detail.analyses.some(
        (item) => item.analysis_version === currentAnalysisVersion,
      );

    const nextAnalysis = analysisExists
      ? detail.analyses.find(
          (item) => item.analysis_version === currentAnalysisVersion,
        )
      : detail.analyses[0];

    this.selectedAnalysisVersionState.set(
      nextAnalysis?.analysis_version ?? null,
    );

    const currentNarrativeVersion = this.selectedNarrativeVersionState();
    const narrativeExists =
      !isNewReport &&
      currentNarrativeVersion !== null &&
      detail.narratives.some(
        (item) => item.narrative_version === currentNarrativeVersion,
      );

    if (narrativeExists) {
      return;
    }

    if (
      nextAnalysis !== undefined &&
      detail.narratives.some(
        (item) => item.narrative_version === nextAnalysis.narrative_version,
      )
    ) {
      this.selectedNarrativeVersionState.set(nextAnalysis.narrative_version);
      return;
    }

    this.selectedNarrativeVersionState.set(
      detail.narratives[0]?.narrative_version ?? null,
    );
  }
}
