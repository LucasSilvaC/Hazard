import { Evidence } from '../../../core/contracts';

export interface NarrativeSegment {
  readonly text: string;
  readonly start: number;
  readonly end: number;
  readonly highlighted: boolean;
  readonly active: boolean;
  readonly matchCount: number;
}

export interface NarrativeSegmentResult {
  readonly segments: readonly NarrativeSegment[];
  readonly matchedCount: number;
  readonly unmatchedQuotes: readonly string[];
}

interface MatchedSpan {
  readonly start: number;
  readonly end: number;
  readonly quote: string;
}

function hasValidOffsetMatch(
  narrative: string,
  evidence: Evidence,
): evidence is Evidence & { readonly start: number; readonly end: number } {
  const { start, end, quote } = evidence;
  if (typeof start !== 'number' || typeof end !== 'number') {
    return false;
  }
  if (!Number.isInteger(start) || !Number.isInteger(end)) {
    return false;
  }
  if (start < 0 || end <= start || end > narrative.length) {
    return false;
  }
  return narrative.slice(start, end) === quote;
}

/** Posição literal da evidência: os offsets, se conferirem, ou a primeira ocorrência. */
export function locateEvidence(
  narrative: string,
  evidence: Evidence,
): { readonly start: number; readonly end: number } | null {
  if (evidence.quote.length === 0) {
    return null;
  }
  if (hasValidOffsetMatch(narrative, evidence)) {
    return { start: evidence.start, end: evidence.end };
  }
  const start = narrative.indexOf(evidence.quote);
  return start === -1 ? null : { start, end: start + evidence.quote.length };
}

export function buildNarrativeSegments(
  narrative: string,
  evidences: readonly Evidence[],
  activeQuote: string | null = null,
): NarrativeSegmentResult {
  const activeTarget =
    typeof activeQuote === 'string' && activeQuote.length > 0
      ? activeQuote
      : null;

  const spanMap = new Map<string, MatchedSpan>();
  const unmatchedSet = new Set<string>();

  for (const evidence of evidences) {
    const quote = evidence.quote;
    if (quote.length === 0) {
      continue;
    }

    if (hasValidOffsetMatch(narrative, evidence)) {
      const key = `${evidence.start}:${evidence.end}`;
      if (!spanMap.has(key)) {
        spanMap.set(key, {
          start: evidence.start,
          end: evidence.end,
          quote,
        });
      }
      continue;
    }

    const index = narrative.indexOf(quote);
    if (index !== -1) {
      const end = index + quote.length;
      const key = `${index}:${end}`;
      if (!spanMap.has(key)) {
        spanMap.set(key, {
          start: index,
          end,
          quote,
        });
      }
    } else {
      unmatchedSet.add(quote);
    }
  }

  const matchedSpans = Array.from(spanMap.values());
  const unmatchedQuotes = Array.from(unmatchedSet.values());

  if (narrative.length === 0) {
    return {
      segments: [],
      matchedCount: 0,
      unmatchedQuotes,
    };
  }

  if (matchedSpans.length === 0) {
    return {
      segments: [
        {
          text: narrative,
          start: 0,
          end: narrative.length,
          highlighted: false,
          active: false,
          matchCount: 0,
        },
      ],
      matchedCount: 0,
      unmatchedQuotes,
    };
  }

  const pointSet = new Set<number>([0, narrative.length]);
  for (const span of matchedSpans) {
    pointSet.add(span.start);
    pointSet.add(span.end);
  }
  const points = Array.from(pointSet).sort((a, b) => a - b);

  const rawSegments: NarrativeSegment[] = [];
  for (let i = 0; i < points.length - 1; i += 1) {
    const start = points[i];
    const end = points[i + 1];
    if (start === undefined || end === undefined || end <= start) {
      continue;
    }

    const covering = matchedSpans.filter(
      (span) => span.start <= start && span.end >= end,
    );
    const matchCount = covering.length;
    const highlighted = matchCount > 0;
    const active =
      activeTarget !== null &&
      covering.some((span) => span.quote === activeTarget);

    const previous = rawSegments[rawSegments.length - 1];
    if (
      previous !== undefined &&
      previous.highlighted === highlighted &&
      previous.active === active &&
      previous.matchCount === matchCount &&
      previous.end === start
    ) {
      rawSegments[rawSegments.length - 1] = {
        text: narrative.slice(previous.start, end),
        start: previous.start,
        end,
        highlighted,
        active,
        matchCount,
      };
    } else {
      rawSegments.push({
        text: narrative.slice(start, end),
        start,
        end,
        highlighted,
        active,
        matchCount,
      });
    }
  }

  return {
    segments: rawSegments,
    matchedCount: matchedSpans.length,
    unmatchedQuotes,
  };
}
