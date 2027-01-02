import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { OverviewResponse } from '../../core/contracts';
import { BadgeTone, MetricTile, formatInteger, formatPercent } from '../../shared/ui';

@Component({
  selector: 'section[hzOverviewMetrics]',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [MetricTile],
  templateUrl: './overview-metrics.html',
})
export class OverviewMetrics {
  readonly overview = input.required<OverviewResponse>();
  readonly totalHumanReviews = input.required<number>();
  readonly reviewRequiredRate = input.required<number | null>();

  protected readonly formatCount = formatInteger;

  protected readonly reviewRequiredRateDisplay = computed<string>(() => {
    const rate = this.reviewRequiredRate();
    return rate === null ? '\u2014' : formatPercent(rate);
  });

  protected readonly reviewRequiredTone = computed<BadgeTone>(() => {
    const rate = this.reviewRequiredRate();
    return rate !== null && rate > 0 ? 'warning' : 'neutral';
  });

  protected readonly pendingReviewTone = computed<BadgeTone>(() =>
    this.overview().totals.pending_review_count > 0 ? 'warning' : 'success',
  );

  protected readonly reportsHint = computed<string>(() => {
    const totals = this.overview().totals;
    return `${formatInteger(totals.total_narratives)} narrativas \u00b7 ${formatInteger(totals.active_jobs_count)} jobs ativos \u00b7 ${formatInteger(totals.failed_jobs_count)} falhos`;
  });

  protected readonly reviewRequiredHint = computed<string>(() => {
    const totals = this.overview().totals;
    return `${formatInteger(totals.review_required_analyses)} de ${formatInteger(totals.total_analyses)} an\u00e1lises publicadas`;
  });

  protected readonly pendingReviewHint = computed<string>(() =>
    `${formatInteger(this.overview().totals.reviewed_analyses_count)} an\u00e1lises revisadas`,
  );

  protected readonly humanReviewsHint = computed<string>(() => {
    const decisions = this.overview().review_decisions;
    return `${formatInteger(decisions.approved)} aprov. \u00b7 ${formatInteger(decisions.corrected)} corr. \u00b7 ${formatInteger(decisions.rejected)} rej.`;
  });
}
