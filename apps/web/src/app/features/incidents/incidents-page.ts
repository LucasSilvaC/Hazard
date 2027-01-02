import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  inject,
  signal,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import {
  IncidentAnalysisStatusFilter,
  IncidentReviewStateFilter,
  JobState,
} from '../../core/contracts';
import {
  EmptyState,
  ErrorBanner,
  MetricTile,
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
} from '../../shared/ui';
import { ImportIncidentDrawer } from './components/import-incident-drawer';
import { ImportAndScheduleInput, IncidentsFacade } from './incidents.facade';

function parseJobStateFilter(value: string): JobState | '' {
  if (
    value === 'queued' ||
    value === 'running' ||
    value === 'succeeded' ||
    value === 'failed'
  ) {
    return value;
  }
  return '';
}

function parseAnalysisStatusFilter(
  value: string,
): IncidentAnalysisStatusFilter | '' {
  if (
    value === 'completed' ||
    value === 'review_required' ||
    value === 'none'
  ) {
    return value;
  }
  return '';
}

function parseReviewStateFilter(value: string): IncidentReviewStateFilter {
  if (value === 'pending' || value === 'reviewed' || value === 'all') {
    return value;
  }
  return 'all';
}

@Component({
  selector: 'hz-incidents-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  providers: [IncidentsFacade],
  imports: [
    RouterLink,
    PageHeader, RefreshButton,
    MetricTile,
    StatusBadge,
    EmptyState,
    ErrorBanner,
    ImportIncidentDrawer,
  ],
  templateUrl: './incidents-page.html',
})
export class IncidentsPage implements OnInit {
  protected readonly facade = inject(IncidentsFacade);
  protected readonly importDrawerOpen = signal(false);
  protected readonly searchDraft = signal('');

  ngOnInit(): void {
    this.facade.loadIncidents();
    this.facade.loadProfiles();
  }

  protected refresh(): void {
    this.facade.loadIncidents();
  }

  protected openImportDrawer(): void {
    if (this.facade.profiles().length === 0 && !this.facade.profilesLoading()) {
      this.facade.loadProfiles();
    }
    this.importDrawerOpen.set(true);
  }

  protected closeImportDrawer(): void {
    this.importDrawerOpen.set(false);
  }

  protected handleImportSubmit(payload: ImportAndScheduleInput): void {
    void this.facade.importAndSchedule(payload);
  }

  protected handleSearchSubmit(event: Event): void {
    event.preventDefault();
    this.facade.updateFilters({ q: this.searchDraft() });
  }

  protected handleJobStateChange(event: Event): void {
    this.facade.updateFilters({
      job_state: parseJobStateFilter(this.readSelectValue(event)),
    });
  }

  protected handleAnalysisStatusChange(event: Event): void {
    this.facade.updateFilters({
      analysis_status: parseAnalysisStatusFilter(this.readSelectValue(event)),
    });
  }

  protected handleReviewStateChange(event: Event): void {
    this.facade.updateFilters({
      review_state: parseReviewStateFilter(this.readSelectValue(event)),
    });
  }

  protected clearFilters(): void {
    this.searchDraft.set('');
    this.facade.resetFilters();
  }

  protected readInputValue(event: Event): string {
    const target = event.target;
    return target instanceof HTMLInputElement ? target.value : '';
  }

  protected readSelectValue(event: Event): string {
    const target = event.target;
    return target instanceof HTMLSelectElement ? target.value : '';
  }

  protected formatJobState = jobStateLabel;
  protected resolveJobTone = jobStateTone;
  protected formatAnalysisStatus = analysisStatusLabel;
  protected resolveAnalysisTone = analysisStatusTone;
  protected formatReviewDecision = reviewDecisionLabel;
  protected resolveReviewTone = reviewDecisionTone;
  protected formatUpdatedAt = formatDateTime;
}
