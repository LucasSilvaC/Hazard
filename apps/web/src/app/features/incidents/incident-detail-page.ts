import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  computed,
  effect,
  inject,
  input,
  signal,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import {
  ProposalDisposition,
  RetrievalSummary,
  RetrievedCase,
} from '../../core/contracts';
import {
  EmptyState,
  ErrorBanner,
  EvidenceHighlighter,
  PageHeader,
  RefreshButton,
  StatusBadge,
  analysisStatusLabel,
  analysisStatusTone,
  formatDateTime,
  jobStateLabel,
  jobStateTone,
  reviewDecisionLabel,
  reviewDecisionTone,
  shortId,
} from '../../shared/ui';
import { IncidentJobHistory } from './components/incident-job-history';
import { IncidentDetailFacade } from './incident-detail.facade';

function isRecord(value: unknown): value is Readonly<Record<string, unknown>> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isRetrievedCase(value: unknown): value is RetrievedCase {
  if (!isRecord(value)) {
    return false;
  }
  return (
    typeof value['report_id'] === 'string' &&
    value['report_id'].trim().length > 0
  );
}

function extractRetrievedCases(
  retrieval: RetrievalSummary | null | undefined,
): readonly RetrievedCase[] {
  if (retrieval === null || retrieval === undefined) {
    return [];
  }
  const rawCases: unknown = retrieval.cases;
  if (!Array.isArray(rawCases)) {
    return [];
  }
  return rawCases.filter(isRetrievedCase);
}

function extractRetrievalIndexNote(
  retrieval: RetrievalSummary | null | undefined,
): string | null {
  if (retrieval === null || retrieval === undefined) {
    return null;
  }
  const indexInfo = retrieval.index;
  if (!isRecord(indexInfo)) {
    return null;
  }
  const mode = indexInfo['mode'];
  const status = indexInfo['status'];
  const name = indexInfo['name'];
  const parts: string[] = [];
  if (typeof name === 'string' && name.trim().length > 0) {
    parts.push(name.trim());
  }
  if (typeof mode === 'string' && mode.trim().length > 0) {
    parts.push(mode.trim());
  }
  if (typeof status === 'string' && status.trim().length > 0) {
    parts.push(status.trim());
  }
  return parts.length > 0 ? parts.join(' · ') : null;
}

function formatDispositionLabel(disposition: ProposalDisposition): string {
  switch (disposition) {
    case 'determined':
      return 'Determinada';
    case 'ambiguous':
      return 'Ambígua';
    case 'insufficient_evidence':
      return 'Evidência insuficiente';
  }
}

@Component({
  selector: 'hz-incident-detail-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  providers: [IncidentDetailFacade],
  imports: [
    RouterLink,
    PageHeader, RefreshButton,
    StatusBadge,
    ErrorBanner,
    EmptyState,
    EvidenceHighlighter,
    IncidentJobHistory,
  ],
  templateUrl: './incident-detail-page.html',
})
export class IncidentDetailPage implements OnInit {
  readonly reportId = input.required<string>();

  protected readonly facade = inject(IncidentDetailFacade);
  protected readonly scheduleNarrativeVersion = signal('');
  protected readonly scheduleProfileId = signal('');

  protected readonly headerSubtitle = computed(() => {
    const acn = this.facade.incident()?.acn;
    return acn !== undefined ? `Incidente · ACN ${acn}` : 'Detalhe do incidente';
  });

  protected readonly narrativeAnalysisMismatch = computed(() => {
    const narrative = this.facade.selectedNarrative();
    const analysis = this.facade.selectedAnalysis();
    if (narrative === null || analysis === null) {
      return false;
    }
    return narrative.narrative_version !== analysis.narrative_version;
  });

  protected readonly retrievedCases = computed(() =>
    extractRetrievedCases(this.facade.selectedAnalysis()?.result.retrieval),
  );

  protected readonly retrievalIndexNote = computed(() =>
    extractRetrievalIndexNote(this.facade.selectedAnalysis()?.result.retrieval),
  );

  protected readonly canSchedule = computed(
    () =>
      !this.facade.scheduling() &&
      this.scheduleNarrativeVersion().trim().length > 0 &&
      this.scheduleProfileId().trim().length > 0,
  );

  constructor() {
    effect(() => {
      const id = this.reportId();
      if (id.trim().length > 0) {
        this.facade.load(id);
      }
    });

    effect(() => {
      const detail = this.facade.incident();
      const selectedVersion = this.facade.selectedNarrative()?.narrative_version;
      if (detail === null || detail.narratives.length === 0) {
        return;
      }
      const current = this.scheduleNarrativeVersion();
      const exists = detail.narratives.some(
        (item) => item.narrative_version === current,
      );
      if (!exists) {
        this.scheduleNarrativeVersion.set(
          selectedVersion ?? detail.narratives[0]?.narrative_version ?? '',
        );
      }
    });

    effect(() => {
      const profiles = this.facade.profiles();
      if (this.scheduleProfileId() === '' && profiles.length > 0) {
        const preferred =
          profiles.find((item) => item.profile_id === 'deterministic.v1') ??
          profiles[0];
        if (preferred !== undefined) {
          this.scheduleProfileId.set(preferred.profile_id);
        }
      }
    });
  }

  ngOnInit(): void {
    this.facade.loadProfiles();
  }

  protected reload(): void {
    this.facade.load(this.reportId());
  }

  protected handleScheduleSubmit(event: Event): void {
    event.preventDefault();
    if (!this.canSchedule()) {
      return;
    }
    void this.facade.scheduleAnalysis(
      this.scheduleNarrativeVersion().trim(),
      this.scheduleProfileId().trim(),
    );
  }

  protected readSelectValue(event: Event): string {
    const target = event.target;
    return target instanceof HTMLSelectElement ? target.value : '';
  }

  protected formatScore(score: number): string {
    return Number.isFinite(score) ? score.toFixed(3) : '—';
  }

  protected formatDisposition = formatDispositionLabel;
  protected formatJobState = jobStateLabel;
  protected resolveJobTone = jobStateTone;
  protected formatAnalysisStatus = analysisStatusLabel;
  protected resolveAnalysisTone = analysisStatusTone;
  protected formatReviewDecision = reviewDecisionLabel;
  protected resolveReviewTone = reviewDecisionTone;
  protected formatDate = formatDateTime;
  protected formatShortId = shortId;
}
