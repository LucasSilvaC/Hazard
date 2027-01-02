import type { EChartsCoreOption } from 'echarts/core';
import { ATTEMPT_OUTCOMES, JobReliability, ProfileBudgetSummary } from '../../core/contracts';
import { CHART, CHART_SEQUENCE, CHART_TEXT_STYLE } from '../../shared/ui/echarts-panel/chart-theme';
import { attemptOutcomeLabel } from '../../shared/ui/formatters';

export function buildBudgetChart(budgets: readonly ProfileBudgetSummary[]): EChartsCoreOption {
  const percent = (amount: number, limit: number): number =>
    limit > 0 ? (amount / limit) * 100 : 0;
  return {
    textStyle: CHART_TEXT_STYLE,
    color: CHART_SEQUENCE,
    tooltip: {
      trigger: 'axis',
      renderMode: 'richText',
      valueFormatter: (amount: unknown) =>
        typeof amount === 'number' ? `${amount.toFixed(2)}%` : '—',
    },
    legend: { bottom: 0 },
    grid: { top: 12, right: 24, bottom: 64, left: 12, containLabel: true },
    xAxis: { type: 'value', name: '% do limite', nameLocation: 'middle', nameGap: 28, min: 0, axisLabel: { formatter: '{value}%' } },
    yAxis: {
      type: 'category',
      data: budgets.map((budget) => budget.profile_id),
      axisLabel: { width: 140, overflow: 'truncate' },
    },
    series: [
      {
        type: 'bar',
        name: 'Gasto realizado',
        stack: 'budget',
        color: CHART.accent,
        data: budgets.map((budget) => percent(budget.spent, budget.budget_limit)),
      },
      {
        type: 'bar',
        name: 'Saldo retido',
        stack: 'budget',
        color: CHART.warning,
        data: budgets.map((budget) => percent(budget.held, budget.budget_limit)),
      },
      {
        type: 'bar',
        name: 'Saldo disponível',
        stack: 'budget',
        color: CHART.grid,
        data: budgets.map((budget) => percent(budget.remaining, budget.budget_limit)),
      },
    ],
  };
}

export function buildReliabilityChart(reliability: JobReliability): EChartsCoreOption {
  const states = reliability.states;
  return {
    textStyle: CHART_TEXT_STYLE,
    color: CHART_SEQUENCE,
    tooltip: { trigger: 'item', renderMode: 'richText' },
    legend: { bottom: 0, type: 'scroll' },
    series: [
      {
        name: 'Estados de jobs',
        type: 'pie',
        radius: ['28%', '46%'],
        center: ['25%', '42%'],
        stillShowZeroSum: false,
        showEmptyCircle: false,
        label: { show: false },
        data: [
          { name: 'Na fila', value: states.queued, itemStyle: { color: CHART.info } },
          { name: 'Em execução', value: states.running, itemStyle: { color: CHART.accent } },
          { name: 'Jobs concluídos', value: states.succeeded, itemStyle: { color: CHART.success } },
          { name: 'Jobs falhos', value: states.failed, itemStyle: { color: CHART.danger } },
        ],
      },
      {
        name: 'Desfechos de tentativas',
        type: 'pie',
        radius: ['28%', '46%'],
        center: ['75%', '42%'],
        stillShowZeroSum: false,
        showEmptyCircle: false,
        label: { show: false },
        data: ATTEMPT_OUTCOMES.map((outcome) => ({
          name: attemptOutcomeLabel(outcome),
          value: reliability.outcomes[outcome],
        })),
      },
    ],
  };
}
