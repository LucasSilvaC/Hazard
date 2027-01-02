import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { Job } from '../../../core/contracts';
import {
  StatusBadge,
  formatDateTime,
  jobStateLabel,
  jobStateTone,
  shortId,
} from '../../../shared/ui';

@Component({
  selector: 'section[hzIncidentJobHistory]',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [StatusBadge],
  templateUrl: './incident-job-history.html',
})
export class IncidentJobHistory {
  readonly jobs = input.required<readonly Job[]>();

  protected readonly formatDate = formatDateTime;
  protected readonly formatJobState = jobStateLabel;
  protected readonly formatShortId = shortId;
  protected readonly resolveJobTone = jobStateTone;
}
