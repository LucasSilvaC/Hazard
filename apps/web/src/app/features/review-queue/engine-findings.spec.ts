import { AnalysisResult } from '../../core/contracts';
import { buildEngineFindings, buildFindingSegments } from './engine-findings';
import { buildIncidentDetail } from './review-queue.fixtures';

const NARRATIVE =
  'The panel latch remained loose. The checklist step was skipped. We departed.';

function result(overrides: Partial<AnalysisResult>): AnalysisResult {
  const base = buildIncidentDetail('v').analyses[0]?.result;
  if (base === undefined) {
    throw new Error('Expected fixture analysis');
  }
  return { ...base, published: null, status: 'review_required', ...overrides };
}

function draft(response: unknown, validation = 'valid'): AnalysisResult {
  return result({
    attempts: [
      { node: 'retrieve', outcome: 'success' },
      { node: 'infer', outcome: 'success', response },
      { node: 'validate', outcome: validation },
      { node: 'finalize', outcome: 'review_required' },
    ],
  });
}

const factor = (statement: string, ...quotes: string[]) => ({
  statement,
  evidence: quotes.map((quote) => ({ quote })),
});

describe('buildEngineFindings', () => {
  it('lê a resposta não publicada como objeto ou JSON e marca a origem', () => {
    const response = {
      classification: null,
      factors: [factor('Trava solta', 'panel latch remained loose')],
    };
    for (const raw of [response, JSON.stringify(response)]) {
      const findings = buildEngineFindings(draft(raw), NARRATIVE);
      expect(findings?.published).toBe(false);
      expect(findings?.classification).toBeNull();
      expect(findings?.factors).toEqual([
        {
          number: 1,
          statement: 'Trava solta',
          quotes: [{ text: 'panel latch remained loose', span: { start: 4, end: 30 } }],
        },
      ]);
    }
  });

  it('descarta citações que não existem literalmente no relato', () => {
    const findings = buildEngineFindings(
      draft({
        classification: { label: 'Aircraft', evidence: [{ quote: 'engine fire' }] },
        factors: [
          factor('Inventado', 'engine fire'),
          factor('Etapa pulada', 'engine fire', 'checklist step was skipped'),
        ],
      }),
      NARRATIVE,
    );
    expect(findings?.classification).toBeNull();
    expect(findings?.factors.map((item) => [item.number, item.quotes.length])).toEqual([
      [1, 1],
    ]);
  });

  it('ignora resposta reprovada, sem validação ou seguida de falha', () => {
    const response = { factors: [factor('Trava', 'panel latch')] };
    expect(buildEngineFindings(draft(response, 'invalid'), NARRATIVE)).toBeNull();
    expect(
      buildEngineFindings(
        result({ attempts: [{ node: 'infer', outcome: 'success', response }] }),
        NARRATIVE,
      ),
    ).toBeNull();
    expect(
      buildEngineFindings(
        result({
          attempts: [
            { node: 'infer', outcome: 'success', response },
            { node: 'validate', outcome: 'valid' },
            { node: 'infer', outcome: 'provider_error', response },
          ],
        }),
        NARRATIVE,
      ),
    ).toBeNull();
  });

  it('usa a resposta corrigida, não a primeira', () => {
    const findings = buildEngineFindings(
      result({
        attempts: [
          { node: 'infer', outcome: 'success', response: { factors: [factor('A', 'panel latch')] } },
          { node: 'validate', outcome: 'invalid' },
          { node: 'correct', outcome: 'scheduled' },
          { node: 'infer', outcome: 'success', response: { factors: [factor('B', 'We departed')] } },
          { node: 'validate', outcome: 'valid' },
        ],
      }),
      NARRATIVE,
    );
    expect(findings?.factors.map((item) => item.statement)).toEqual(['B']);
  });

  it('resulta em nada para formatos inesperados', () => {
    for (const raw of [
      undefined,
      null,
      '{quebrado',
      '[]',
      42,
      {},
      { factors: 'x', classification: [] },
      { factors: [null, 3, { statement: 7 }, { statement: 'x', evidence: [{ quote: 9 }] }] },
      { classification: { label: 'Outra', evidence: [{ quote: 'panel latch' }] } },
    ]) {
      expect(buildEngineFindings(draft(raw), NARRATIVE)).toBeNull();
    }
  });

  it('mantém o item publicado sem trecho localizado, mas sem número', () => {
    const base = buildIncidentDetail('v').analyses[0]?.result;
    if (base === undefined) {
      throw new Error('Expected fixture analysis');
    }
    const findings = buildEngineFindings(base, 'texto com panel latch remained loose');
    expect(findings?.published).toBe(true);
    expect(findings?.classification?.number).toBeNull();
    expect(findings?.classification?.quotes[0]?.span).toBeNull();
    expect(findings?.factors[0]?.number).toBe(1);
  });
});

describe('buildFindingSegments', () => {
  const segmentsOf = (...quotes: string[]) => {
    const findings = buildEngineFindings(
      draft({ factors: quotes.map((quote) => factor(quote, quote)) }),
      NARRATIVE,
    );
    return buildFindingSegments(NARRATIVE, findings?.factors ?? []);
  };

  it('numera os itens e preserva o texto completo', () => {
    const segments = segmentsOf('panel latch', 'We departed');
    expect(segments.map((segment) => segment.text).join('')).toBe(NARRATIVE);
    expect(
      segments.filter((segment) => segment.numbers.length > 0),
    ).toMatchObject([
      { text: 'panel latch', numbers: [1], starting: [1] },
      { text: 'We departed', numbers: [2], starting: [2] },
    ]);
  });

  it('mostra os dois números em trechos sobrepostos e repetidos', () => {
    expect(
      segmentsOf('panel latch remained', 'latch remained loose').filter(
        (segment) => segment.numbers.length > 0,
      ),
    ).toMatchObject([
      { text: 'panel ', numbers: [1], starting: [1] },
      { text: 'latch remained', numbers: [1, 2], starting: [2] },
      { text: ' loose', numbers: [2], starting: [] },
    ]);
    expect(
      segmentsOf('panel latch', 'panel latch').filter(
        (segment) => segment.numbers.length > 0,
      ),
    ).toMatchObject([{ text: 'panel latch', numbers: [1, 2], starting: [1, 2] }]);
  });
});
