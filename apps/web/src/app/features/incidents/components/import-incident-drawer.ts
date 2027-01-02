import {
  ChangeDetectionStrategy,
  Component,
  computed,
  effect,
  input,
  output,
  signal,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import { computeUtf8Sha256 } from '../../../core/api';
import { AnalysisProfile, Job } from '../../../core/contracts';
import {
  ErrorBanner,
  StatusBadge,
  jobStateLabel,
  jobStateTone,
  shortId,
} from '../../../shared/ui';
import { ImportAndScheduleInput } from '../incidents.facade';

@Component({
  selector: 'hz-import-incident-drawer',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, ErrorBanner, StatusBadge],
  host: {
    '(document:keydown.escape)': 'handleEscape()',
  },
  templateUrl: './import-incident-drawer.html',
})
export class ImportIncidentDrawer {
  readonly open = input.required<boolean>();
  readonly profiles = input<readonly AnalysisProfile[]>([]);
  readonly profilesLoading = input<boolean>(false);
  readonly importing = input<boolean>(false);
  readonly polling = input<boolean>(false);
  readonly importError = input<string | null>(null);
  readonly activeJob = input<Job | null>(null);
  readonly importedReportId = input<string | null>(null);

  readonly closeDrawer = output<void>();
  readonly submitImport = output<ImportAndScheduleInput>();
  readonly resetRequested = output<void>();

  protected readonly acn = signal('');
  protected readonly sourceRevision = signal('asrs.2026.01');
  protected readonly reportId = signal('');
  protected readonly groupId = signal('maintenance-sample');
  protected readonly narrativeVersion = signal('v1');
  protected readonly narrative = signal('');
  protected readonly profileId = signal('');
  protected readonly profileTouched = signal(false);

  protected readonly narrativeSha256 = signal('');
  protected readonly hashing = signal(false);

  private hashGeneration = 0;

  protected readonly narrativeByteLength = computed(
    () => new TextEncoder().encode(this.narrative()).length,
  );

  protected readonly canSubmit = computed(() => {
    if (this.importing()) {
      return false;
    }
    return (
      this.acn().trim().length > 0 &&
      this.sourceRevision().trim().length > 0 &&
      this.reportId().trim().length > 0 &&
      this.groupId().trim().length > 0 &&
      this.narrativeVersion().trim().length > 0 &&
      this.narrative().trim().length > 0
    );
  });

  constructor() {
    effect(() => {
      const available = this.profiles();
      if (!this.profileTouched() && this.profileId() === '' && available.length > 0) {
        const preferred =
          available.find((item) => item.profile_id === 'deterministic.v1') ??
          available[0];
        if (preferred !== undefined) {
          this.profileId.set(preferred.profile_id);
        }
      }
    });

    effect(() => {
      const text = this.narrative();
      const generation = ++this.hashGeneration;
      if (text.length === 0) {
        this.narrativeSha256.set('');
        this.hashing.set(false);
        return;
      }
      this.hashing.set(true);
      void computeUtf8Sha256(text).then((digest) => {
        if (generation === this.hashGeneration) {
          this.narrativeSha256.set(digest);
          this.hashing.set(false);
        }
      });
    });
  }

  protected handleEscape(): void {
    if (this.open()) {
      this.requestClose();
    }
  }

  protected handleBackdropClick(event: MouseEvent): void {
    if (event.target === event.currentTarget) {
      this.requestClose();
    }
  }

  protected requestClose(): void {
    this.closeDrawer.emit();
  }

  protected clearForm(): void {
    this.acn.set('');
    this.sourceRevision.set('asrs.2026.01');
    this.reportId.set('');
    this.groupId.set('maintenance-sample');
    this.narrativeVersion.set('v1');
    this.narrative.set('');
    this.resetRequested.emit();
  }

  protected handleProfileChange(event: Event): void {
    this.profileTouched.set(true);
    this.profileId.set(this.readSelectValue(event));
  }

  protected handleSubmit(event: Event): void {
    event.preventDefault();
    if (!this.canSubmit()) {
      return;
    }

    const selectedProfile = this.profileId().trim();
    this.submitImport.emit({
      acn: this.acn().trim(),
      sourceRevision: this.sourceRevision().trim(),
      reportId: this.reportId().trim(),
      groupId: this.groupId().trim(),
      narrativeVersion: this.narrativeVersion().trim(),
      narrative: this.narrative(),
      profileId: selectedProfile.length > 0 ? selectedProfile : null,
    });
  }

  protected readInputValue(event: Event): string {
    const target = event.target;
    return target instanceof HTMLInputElement ? target.value : '';
  }

  protected readTextareaValue(event: Event): string {
    const target = event.target;
    return target instanceof HTMLTextAreaElement ? target.value : '';
  }

  protected readSelectValue(event: Event): string {
    const target = event.target;
    return target instanceof HTMLSelectElement ? target.value : '';
  }

  protected formatJobState = jobStateLabel;
  protected resolveJobTone = jobStateTone;
  protected formatShortId = shortId;
}
