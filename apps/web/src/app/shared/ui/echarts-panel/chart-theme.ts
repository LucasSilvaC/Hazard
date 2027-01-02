/**
 * Cores dos gráficos. O ECharts desenha em canvas e não lê variáveis CSS, então os
 * valores repetem `styles/tokens.css`; `npm run design:build` falha se divergirem.
 */
export const CHART = {
  surface: '#ffffff',
  ink: '#1c2730',
  onInk: '#f2f4f5',
  text: '#46515a',
  axis: '#89949b',
  grid: '#cfd5d9',
  muted: '#68737a',
  accent: '#2f4f6b',
  success: '#5d7d5d',
  warning: '#957a33',
  info: '#6f949c',
  danger: '#86453a',
} as const;

export const CHART_SEQUENCE: string[] = [
  CHART.success,
  CHART.warning,
  CHART.info,
  CHART.danger,
  CHART.muted,
];

export const CHART_TEXT_STYLE = {
  color: CHART.text,
  fontFamily: "'Public Sans Variable', 'Segoe UI', sans-serif",
} as const;
