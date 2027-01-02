import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  computed,
  inject,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import { OVERVIEW_WINDOW_OPTIONS } from '../../core/contracts';
import {
  EChartsCoreOption,
  EChartsPanel,
  EmptyState,
  ErrorBanner,
  AircraftPlate,
  PageHeader,
  RefreshButton,
  formatDateTime,
  formatInteger,
} from '../../shared/ui';
import {
  buildDailySeriesChartOption,
  buildReviewDecisionsChartOption,
  buildTaxonomyChartOption,
} from './overview-charts';
import { OverviewFacade } from './overview.facade';
import { OverviewMetrics } from './overview-metrics';

@Component({
  selector: 'hz-overview-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  providers: [OverviewFacade],
  imports: [
    RouterLink,
    AircraftPlate,
    PageHeader, RefreshButton,
    EChartsPanel,
    EmptyState,
    ErrorBanner,
    OverviewMetrics,
  ],
  templateUrl: './overview-page.html',
})
export class OverviewPage implements OnInit {
  protected readonly facade = inject(OverviewFacade);

  protected readonly windowOptions = OVERVIEW_WINDOW_OPTIONS;
  protected readonly skeletonKpiSlots = [1, 2, 3, 4];
  protected readonly skeletonChartSlots = [1, 2];

  protected readonly formatCount = formatInteger;
  protected readonly formatTimestamp = formatDateTime;

  protected readonly dailySeriesOption = computed<EChartsCoreOption>(() =>
    buildDailySeriesChartOption(this.facade.data()?.daily_series ?? []),
  );

  protected readonly taxonomyOption = computed<EChartsCoreOption>(() =>
    buildTaxonomyChartOption(this.facade.data()?.taxonomy_distribution ?? []),
  );

  protected readonly reviewDecisionsOption = computed<EChartsCoreOption>(() =>
    buildReviewDecisionsChartOption(
      this.facade.data()?.review_decisions ?? {
        approved: 0,
        corrected: 0,
        rejected: 0,
      },
    ),
  );

  ngOnInit(): void {
    this.facade.load();
  }
}
