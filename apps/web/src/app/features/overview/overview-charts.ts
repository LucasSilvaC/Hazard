import type { EChartsCoreOption } from 'echarts/core';
import {
  DailySeriesPoint,
  ReviewDecisionCounts,
  TAXONOMY_LABELS,
  TaxonomyDistributionItem,
  TaxonomyLabel,
} from '../../core/contracts';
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
    tooltip: {
      trigger: 'axis',
      backgroundColor: '#0f172a',
      borderWidth: 0,
      textStyle: {
        color: '#f8fafc',
        fontSize: 12,
      },
    },
    legend: {
      bottom: 0,
      icon: 'roundRect',
      itemWidth: 10,
      itemHeight: 10,
      textStyle: {
        color: '#475569',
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
        lineStyle: { color: '#cbd5e1' },
      },
      axisLabel: {
        color: '#64748b',
        fontSize: 11,
      },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      splitLine: {
        lineStyle: {
          color: '#e2e8f0',
          type: 'dashed',
        },
      },
      axisLabel: {
        color: '#64748b',
        fontSize: 11,
      },
    },
    series: [
      {
        name: 'Concluídas',
        type: 'line',
        smooth: true,
        showSymbol: showSymbols,
        symbolSize: 6,
        color: '#10b981',
        lineStyle: {
          width: 2.25,
          color: '#10b981',
        },
        data: completedData,
      },
      {
        name: 'Revisão necessária',
        type: 'line',
        smooth: true,
        showSymbol: showSymbols,
        symbolSize: 6,
        color: '#f59e0b',
        lineStyle: {
          width: 2.25,
          color: '#f59e0b',
        },
        data: reviewRequiredData,
      },
      {
        name: 'Revisões humanas',
        type: 'line',
        smooth: true,
        showSymbol: showSymbols,
        symbolSize: 6,
        color: '#7c42e6',
        lineStyle: {
          width: 2.25,
          color: '#7c42e6',
        },
        data: humanReviewsData,
      },
      {
        name: 'Jobs criados',
        type: 'line',
        smooth: false,
        showSymbol: showSymbols,
        symbolSize: 5,
        color: '#64748b',
        lineStyle: {
          width: 1.75,
          type: 'dashed',
          color: '#64748b',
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
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow',
      },
      backgroundColor: '#0f172a',
      borderWidth: 0,
      textStyle: {
        color: '#f8fafc',
        fontSize: 12,
      },
    },
    legend: {
      bottom: 0,
      icon: 'roundRect',
      itemWidth: 10,
      itemHeight: 10,
      textStyle: {
        color: '#475569',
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
          color: '#e2e8f0',
          type: 'dashed',
        },
      },
      axisLabel: {
        color: '#64748b',
        fontSize: 11,
      },
    },
    yAxis: {
      type: 'category',
      inverse: true,
      data: categories,
      axisLine: {
        lineStyle: { color: '#cbd5e1' },
      },
      axisLabel: {
        color: '#334155',
        fontSize: 12,
      },
    },
    series: [
      {
        name: 'Proposta do motor',
        type: 'bar',
        barMaxWidth: 14,
        color: '#475569',
        itemStyle: {
          color: '#475569',
          borderRadius: [0, 4, 4, 0],
        },
        data: engineCounts,
      },
      {
        name: 'Correção humana',
        type: 'bar',
        barMaxWidth: 14,
        color: '#7c42e6',
        itemStyle: {
          color: '#7c42e6',
          borderRadius: [0, 4, 4, 0],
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
    tooltip: {
      trigger: 'item',
      backgroundColor: '#0f172a',
      borderWidth: 0,
      textStyle: {
        color: '#f8fafc',
        fontSize: 12,
      },
    },
    legend: {
      bottom: 0,
      icon: 'circle',
      itemWidth: 10,
      itemHeight: 10,
      textStyle: {
        color: '#475569',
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
          borderColor: '#ffffff',
          borderWidth: 2,
          borderRadius: 4,
        },
        label: {
          show: false,
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 13,
            fontWeight: 600,
            color: '#0f172a',
          },
        },
        data: [
          {
            name: 'Aprovadas',
            value: decisions.approved,
            itemStyle: { color: '#10b981' },
          },
          {
            name: 'Corrigidas',
            value: decisions.corrected,
            itemStyle: { color: '#0284c7' },
          },
          {
            name: 'Rejeitadas',
            value: decisions.rejected,
            itemStyle: { color: '#e11d48' },
          },
        ],
      },
    ],
  };
}
