import {
  AnalysisResult,
  Classification,
  Evidence,
  Factor,
  isTaxonomyLabel,
} from '../../core/contracts';
import { locateEvidence } from '../../shared/ui';

export interface FindingQuote {
  readonly text: string;
  /** Intervalo na narrativa; nulo quando o trecho publicado não foi localizado. */
  readonly span: { readonly start: number; readonly end: number } | null;
}

export interface Finding {
  /** Número exibido no item e no grifo; nulo quando não há trecho para grifar. */
  readonly number: number | null;
  readonly statement: string;
  readonly quotes: readonly FindingQuote[];
}

export interface EngineFindings {
  readonly published: boolean;
  readonly classification: Finding | null;
  readonly factors: readonly Finding[];
}

export interface FindingSegment {
  readonly text: string;
  readonly start: number;
  /** Itens que citam este pedaço, em ordem crescente. */
  readonly numbers: readonly number[];
  /** Itens cujo trecho começa aqui; recebem o número impresso no texto. */
  readonly starting: readonly number[];
}

function isRecord(value: unknown): value is Readonly<Record<string, unknown>> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isText(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0;
}

function parseJson(raw: unknown): unknown {
  if (typeof raw !== 'string') {
    return raw;
  }
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

function parseEvidence(raw: unknown): readonly Evidence[] {
  if (!Array.isArray(raw)) {
    return [];
  }
  return raw.flatMap((item: unknown) =>
    isRecord(item) && isText(item['quote'])
      ? [
          {
            quote: item['quote'],
            start: typeof item['start'] === 'number' ? item['start'] : null,
            end: typeof item['end'] === 'number' ? item['end'] : null,
          },
        ]
      : [],
  );
}

/**
 * Última resposta do motor, somente se a validação que a seguiu passou.
 * O registro de tentativas não tem contrato fixo; o que fugir do formato é ignorado.
 */
function readDraft(
  attempts: AnalysisResult['attempts'],
): { classification: Classification | null; factors: readonly Factor[] } | null {
  const nodes = attempts.map((entry) => entry['node']);
  const inferIndex = nodes.lastIndexOf('infer');
  const validateIndex = nodes.lastIndexOf('validate');
  const infer = attempts[inferIndex];
  const validation =
    validateIndex > inferIndex ? attempts[validateIndex] : undefined;
  if (infer?.['outcome'] !== 'success' || validation?.['outcome'] !== 'valid') {
    return null;
  }
  const response = parseJson(infer['response']);
  if (!isRecord(response)) {
    return null;
  }
  const classification = response['classification'];
  const factors = response['factors'];
  return {
    classification:
      isRecord(classification) && isTaxonomyLabel(classification['label'])
        ? {
            label: classification['label'],
            evidence: parseEvidence(classification['evidence']),
          }
        : null,
    factors: Array.isArray(factors)
      ? factors.flatMap((factor: unknown) =>
          isRecord(factor) && isText(factor['statement'])
            ? [
                {
                  statement: factor['statement'],
                  evidence: parseEvidence(factor['evidence']),
                },
              ]
            : [],
        )
      : [],
  };
}

export function buildEngineFindings(
  result: AnalysisResult,
  narrative: string,
): EngineFindings | null {
  const published = result.published !== null;
  const source = result.published ?? readDraft(result.attempts);
  if (source === null) {
    return null;
  }

  let count = 0;
  const toFinding = (
    statement: string,
    evidence: readonly Evidence[],
  ): Finding[] => {
    const quotes = evidence
      .map((item) => ({ text: item.quote, span: locateEvidence(narrative, item) }))
      .filter((quote) => published || quote.span !== null);
    if (!published && quotes.length === 0) {
      return [];
    }
    const located = quotes.some((quote) => quote.span !== null);
    return [{ number: located ? (count += 1) : null, statement, quotes }];
  };

  const classification =
    source.classification === null
      ? null
      : (toFinding(source.classification.label, source.classification.evidence)[0] ??
        null);
  const factors = source.factors.flatMap((factor) =>
    toFinding(factor.statement, factor.evidence),
  );
  return published || classification !== null || factors.length > 0
    ? { published, classification, factors }
    : null;
}

export function buildFindingSegments(
  narrative: string,
  findings: readonly Finding[],
): readonly FindingSegment[] {
  const spans = findings.flatMap(({ number, quotes }) =>
    quotes.flatMap(({ span }) =>
      number === null || span === null ? [] : [{ number, ...span }],
    ),
  );
  const points = [
    ...new Set([
      0,
      narrative.length,
      ...spans.flatMap(({ start, end }) => [start, end]),
    ]),
  ].sort((a, b) => a - b);
  const numbersOf = (matches: typeof spans): readonly number[] =>
    [...new Set(matches.map(({ number }) => number))].sort((a, b) => a - b);

  return points.slice(0, -1).map((start, index) => {
    const end = points[index + 1] ?? narrative.length;
    return {
      text: narrative.slice(start, end),
      start,
      numbers: numbersOf(
        spans.filter((span) => span.start <= start && span.end >= end),
      ),
      starting: numbersOf(spans.filter((span) => span.start === start)),
    };
  });
}
