import { ChangeDetectionStrategy, Component, OnInit, computed, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import {
  EChartsPanel,
  EmptyState,
  ErrorBanner,
  MetricTile,
  PageHeader,
  RefreshButton,
  formatCurrency,
  formatDateTime,
  formatInteger,
  formatPercent,
} from '../../shared/ui';
import { buildBudgetChart, buildReliabilityChart } from './ai-operations-charts';
import { AiOperationsFacade } from './ai-operations.facade';

@Component({
  selector: 'hz-ai-operations-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  providers: [AiOperationsFacade],
  imports: [RouterLink, PageHeader, RefreshButton, MetricTile, EChartsPanel, EmptyState, ErrorBanner],
  templateUrl: './ai-operations-page.html',
})
export class AiOperationsPage implements OnInit {
  readonly facade = inject(AiOperationsFacade);
  protected readonly money = formatCurrency;
  protected readonly integer = formatInteger;
  protected readonly percent = formatPercent;
  protected readonly dateTime = formatDateTime;
  protected readonly budgetChart = computed(() =>
    buildBudgetChart(this.facade.data()?.budgets ?? []),
  );
  protected readonly hasBudgetScale = computed(
    () => this.facade.data()?.budgets.some((budget) => budget.budget_limit > 0) ?? false,
  );
  protected readonly reliabilityChart = computed(() => {
    const reliability = this.facade.data()?.job_reliability;
    return reliability === undefined ? {} : buildReliabilityChart(reliability);
  });

  ngOnInit(): void {
    this.facade.load();
  }

  protected summaryMoney(amount: number | null, currency: string | null): string {
    return currency === null ? 'Indisponível' : formatCurrency(amount, currency);
  }

  protected versionKey(profile: string, graph: string, prompt: string): string {
    return JSON.stringify([profile, graph, prompt]);
  }
}
