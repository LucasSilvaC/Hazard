import {
  AnalysisStatus,
  AttemptOutcome,
  JobState,
  ReviewDecision,
} from '../../core/contracts';
import { BadgeTone } from './status-badge/status-badge';

const PT_BR_DATE_TIME = new Intl.DateTimeFormat('pt-BR', {
  dateStyle: 'short',
  timeStyle: 'short',
});

const PT_BR_INTEGER = new Intl.NumberFormat('pt-BR', {
  maximumFractionDigits: 0,
});

export function formatDateTime(iso: string | Date | null | undefined): string {
  if (iso === null || iso === undefined) {
    return '—';
  }
  const date = iso instanceof Date ? iso : new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return '—';
  }
  return PT_BR_DATE_TIME.format(date);
}

export function shortId(
  id: string | null | undefined,
  length = 8,
): string {
  if (id === null || id === undefined || id.trim().length === 0) {
    return '—';
  }
  return id.length <= length ? id : id.slice(0, length);
}

export function jobStateLabel(state: JobState | null | undefined): string {
  switch (state) {
    case 'queued':
      return 'Na fila';
    case 'running':
      return 'Em execução';
    case 'succeeded':
      return 'Concluído';
    case 'failed':
      return 'Falhou';
    default:
      return 'Sem job';
  }
}

export function analysisStatusLabel(
  status: AnalysisStatus | null | undefined,
): string {
  switch (status) {
    case 'completed':
      return 'Concluída';
    case 'review_required':
      return 'Revisão necessária';
    case 'technical_failure':
      return 'Falha técnica';
    default:
      return 'Sem análise';
  }
}

export function reviewDecisionLabel(
  decision: ReviewDecision | null | undefined,
): string {
  switch (decision) {
    case 'approved':
      return 'Aprovada';
    case 'corrected':
      return 'Corrigida';
    case 'rejected':
      return 'Rejeitada';
    default:
      return 'Pendente';
  }
}

const REVIEW_REASON_LABELS: Readonly<Record<string, string>> = {
  ambiguous: 'Mais de uma categoria possível',
  insufficient_evidence: 'Evidência insuficiente no relato',
  corrections_exhausted: 'Tentativas de correção esgotadas',
  schema_invalid: 'Resposta do motor fora do formato esperado',
  classification_missing: 'Categoria não informada pelo motor',
  narrative_identity_mismatch: 'Resposta vinculada a outra narrativa',
  offset_pair_required: 'Posição do trecho citado incompleta',
  offset_mismatch: 'Posição do trecho citado não confere',
  quote_not_found: 'Trecho citado não existe no relato',
  budget_exhausted: 'Orçamento de inferência esgotado',
  synthetic_profile: 'Perfil de demonstração, sem modelo de linguagem',
};

/** Traduz os códigos do motor; motivos em texto livre passam sem alteração. */
export function reviewReasonLabel(reason: string): string {
  return REVIEW_REASON_LABELS[reason] ?? reason;
}

export function jobStateTone(state: JobState | null | undefined): BadgeTone {
  switch (state) {
    case 'queued':
      return 'info';
    case 'running':
      return 'accent';
    case 'succeeded':
      return 'success';
    case 'failed':
      return 'danger';
    default:
      return 'neutral';
  }
}

export function analysisStatusTone(
  status: AnalysisStatus | null | undefined,
): BadgeTone {
  switch (status) {
    case 'completed':
      return 'success';
    case 'review_required':
      return 'warning';
    case 'technical_failure':
      return 'danger';
    default:
      return 'neutral';
  }
}

export function reviewDecisionTone(
  decision: ReviewDecision | null | undefined,
): BadgeTone {
  switch (decision) {
    case 'approved':
      return 'success';
    case 'corrected':
      return 'info';
    case 'rejected':
      return 'danger';
    default:
      return 'neutral';
  }
}

export function formatInteger(value: number): string {
  if (!Number.isFinite(value)) {
    return '—';
  }
  return PT_BR_INTEGER.format(Math.trunc(value));
}

export function formatPercent(ratio: number, fractionDigits = 1): string {
  if (!Number.isFinite(ratio)) {
    return '—';
  }
  const digits = Math.max(0, Math.min(20, Math.trunc(fractionDigits)));
  return new Intl.NumberFormat('pt-BR', {
    style: 'percent',
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(ratio);
}

export function formatCurrency(
  amount: number | null | undefined,
  currency: string | null = 'USD',
  maximumFractionDigits = 4,
): string {
  if (amount === null || amount === undefined || !Number.isFinite(amount)) {
    return 'Indisponível';
  }

  const maxDigits = Math.max(2, Math.min(20, Math.trunc(maximumFractionDigits)));
  const normalizedCurrency =
    currency !== null && currency.trim().length > 0
      ? currency.trim().toUpperCase()
      : 'USD';

  try {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: normalizedCurrency,
      minimumFractionDigits: 2,
      maximumFractionDigits: maxDigits,
    }).format(amount);
  } catch {
    const formattedNumber = new Intl.NumberFormat('pt-BR', {
      minimumFractionDigits: 2,
      maximumFractionDigits: maxDigits,
    }).format(amount);
    return `${normalizedCurrency} ${formattedNumber}`;
  }
}

export function formatShortDate(isoDate: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate.trim());
  if (match === null) {
    return isoDate;
  }

  const yearText = match[1];
  const monthText = match[2];
  const dayText = match[3];
  if (
    yearText === undefined ||
    monthText === undefined ||
    dayText === undefined
  ) {
    return isoDate;
  }

  const year = Number(yearText);
  const month = Number(monthText);
  const day = Number(dayText);
  if (month < 1 || month > 12 || day < 1 || day > 31) {
    return isoDate;
  }

  const check = new Date(Date.UTC(year, month - 1, day));
  if (
    check.getUTCFullYear() !== year ||
    check.getUTCMonth() !== month - 1 ||
    check.getUTCDate() !== day
  ) {
    return isoDate;
  }

  return `${dayText}/${monthText}`;
}

export function attemptOutcomeLabel(outcome: AttemptOutcome): string {
  switch (outcome) {
    case 'completed':
      return 'Concluída';
    case 'review_required':
      return 'Revisão necessária';
    case 'retryable_error':
      return 'Erro retentável';
    case 'terminal_error':
      return 'Erro terminal';
    case 'lease_expired':
      return 'Lease expirado';
  }
}
