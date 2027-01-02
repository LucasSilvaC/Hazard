import type { EChartsCoreOption } from 'echarts/core';
import {
  DailySeriesPoint,
  ReviewDecisionCounts,
  TAXONOMY_LABELS,
  TaxonomyDistributionItem,
  TaxonomyLabel,
} from '../../core/contracts';
import { CHART, CHART_TEXT_STYLE } from '../../shared/ui/echarts-panel/chart-theme';
import { formatShortDate } from '../../shared/ui/formatters';

export function buildDailySeriesChartOption(
  series: readonly DailySeriesPoint[],
): EChartsCoreOption {
  const labels = series.map((point) => formatShortDate(point.date));
  const completedData = series.map((point) => point.completed_analyses);
  const reviewRequiredData = series.map(
    (point) => point.review_required_analyses,
  );
  const humanReviewsData = series.map((point) => point.human_reviews);
  const jobsCreatedData = series.map((point) => point.jobs_created);
  const showSymbols = series.length <= 14;

  return {
    textStyle: CHART_TEXT_STYLE,
    tooltip: {
      trigger: 'axis',
      backgroundColor: CHART.ink,
      borderWidth: 0,
      textStyle: {
        color: CHART.onInk,
        fontSize: 12,
      },
    },
    legend: {
      bottom: 0,
      itemWidth: 24,
      itemHeight: 10,
      textStyle: {
        color: CHART.text,
        fontSize: 12,
      },
    },
    grid: {
      top: 16,
      right: 16,
      bottom: 42,
      left: 12,
      containLabel: true,
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: labels,
      axisLine: {
        lineStyle: { color: CHART.axis },
      },
      axisLabel: {
        color: CHART.text,
        fontSize: 11,
      },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      splitLine: {
        lineStyle: {
          color: CHART.grid,
          type: 'dashed',
        },
      },
      axisLabel: {
        color: CHART.text,
        fontSize: 11,
      },
    },
    series: [
      {
        name: 'Concluídas',
        type: 'line',
        smooth: false,
        showSymbol: showSymbols,
        symbol: 'circle',
        symbolSize: 6,
        color: CHART.success,
        lineStyle: {
          width: 2.25,
          color: CHART.success,
        },
        data: completedData,
      },
      {
        name: 'Revisão necessária',
        type: 'line',
        smooth: false,
        showSymbol: showSymbols,
        symbol: 'triangle',
        symbolSize: 6,
        color: CHART.warning,
        lineStyle: {
          type: [8, 3],
          width: 2.25,
          color: CHART.warning,
        },
        data: reviewRequiredData,
      },
      {
        name: 'Revisões humanas',
        type: 'line',
        smooth: false,
        showSymbol: showSymbols,
        symbol: 'rect',
        symbolSize: 6,
        color: CHART.accent,
        lineStyle: {
          width: 2.25,
          color: CHART.accent,
        },
        data: humanReviewsData,
      },
      {
        name: 'Jobs criados',
        type: 'line',
        smooth: false,
        showSymbol: showSymbols,
        symbol: 'emptyCircle',
        symbolSize: 5,
        color: CHART.muted,
        lineStyle: {
          width: 1.75,
          type: 'dotted',
          color: CHART.muted,
        },
        data: jobsCreatedData,
      },
    ],
  };
}

export function buildTaxonomyChartOption(
  items: readonly TaxonomyDistributionItem[],
): EChartsCoreOption {
  const byLabel = new Map<TaxonomyLabel, TaxonomyDistributionItem>();
  for (const item of items) {
    byLabel.set(item.label, item);
  }

  const categories = TAXONOMY_LABELS.map((label) => label);
  const engineCounts = TAXONOMY_LABELS.map(
    (label) => byLabel.get(label)?.engine_count ?? 0,
  );
  const humanCorrectedCounts = TAXONOMY_LABELS.map(
    (label) => byLabel.get(label)?.human_corrected_count ?? 0,
  );

  return {
    textStyle: CHART_TEXT_STYLE,
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow',
      },
      backgroundColor: CHART.ink,
      borderWidth: 0,
      textStyle: {
        color: CHART.onInk,
        fontSize: 12,
      },
    },
    legend: {
      bottom: 0,
      itemWidth: 24,
      itemHeight: 10,
      textStyle: {
        color: CHART.text,
        fontSize: 12,
      },
    },
    grid: {
      top: 12,
      right: 20,
      bottom: 40,
      left: 12,
      containLabel: true,
    },
    xAxis: {
      type: 'value',
      minInterval: 1,
      splitLine: {
        lineStyle: {
          color: CHART.grid,
          type: 'dashed',
        },
      },
      axisLabel: {
        color: CHART.text,
        fontSize: 11,
      },
    },
    yAxis: {
      type: 'category',
      inverse: true,
      data: categories,
      axisLine: {
        lineStyle: { color: CHART.axis },
      },
      axisLabel: {
        color: CHART.text,
        fontSize: 12,
      },
    },
    series: [
      {
        name: 'Proposta do motor',
        type: 'bar',
        barMaxWidth: 14,
        color: CHART.muted,
        itemStyle: {
          color: CHART.muted,
                  },
        data: engineCounts,
      },
      {
        name: 'Correção humana',
        type: 'bar',
        barMaxWidth: 14,
        color: CHART.accent,
        itemStyle: {
          color: CHART.accent,
                  },
        data: humanCorrectedCounts,
      },
    ],
  };
}

export function buildReviewDecisionsChartOption(
  decisions: ReviewDecisionCounts,
): EChartsCoreOption {
  return {
    textStyle: CHART_TEXT_STYLE,
    tooltip: {
      trigger: 'item',
      backgroundColor: CHART.ink,
      borderWidth: 0,
      textStyle: {
        color: CHART.onInk,
        fontSize: 12,
      },
    },
    legend: {
      bottom: 0,
      icon: 'rect',
      itemWidth: 10,
      itemHeight: 10,
      textStyle: {
        color: CHART.text,
        fontSize: 12,
      },
    },
    series: [
      {
        name: 'Decisões de revisão',
        type: 'pie',
        radius: ['52%', '78%'],
        center: ['50%', '44%'],
        avoidLabelOverlap: true,
        itemStyle: {
          borderColor: CHART.surface,
          borderWidth: 2,
        },
        label: {
          show: false,
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 13,
            fontWeight: 600,
            color: CHART.ink,
          },
        },
        data: [
          {
            name: 'Aprovadas',
            value: decisions.approved,
            itemStyle: { color: CHART.success },
          },
          {
            name: 'Corrigidas',
            value: decisions.corrected,
            itemStyle: { color: CHART.info },
          },
          {
            name: 'Rejeitadas',
            value: decisions.rejected,
            itemStyle: { color: CHART.danger },
          },
        ],
      },
    ],
  };
}
