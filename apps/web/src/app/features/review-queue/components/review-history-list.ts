import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { HumanReview } from '../../../core/contracts';
import {
  ReadMore,
  StatusBadge,
  formatDateTime,
  reviewDecisionLabel,
  reviewDecisionTone,
  shortId,
} from '../../../shared/ui';

@Component({
  selector: 'hz-review-history-list',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [ReadMore, StatusBadge],
  templateUrl: './review-history-list.html',
})
export class ReviewHistoryList {
  readonly reviews = input.required<readonly HumanReview[]>();

  protected readonly decisionLabel = reviewDecisionLabel;
  protected readonly decisionTone = reviewDecisionTone;
  protected readonly formatTimestamp = formatDateTime;
  protected readonly formatShortId = shortId;
}
