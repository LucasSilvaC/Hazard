import { ReviewQueueItem } from '../../core/contracts';
import {
  neighborOffset,
  parseQueuePosition,
  parseQueueQuery,
  queueQueryFromPosition,
  queueQueryParams,
  resolveNeighbors,
} from './review-queue-query';
import { buildQueueItem } from './review-queue.fixtures';

function queue(...versions: string[]): ReviewQueueItem[] {
  return versions.map((version) => buildQueueItem({ analysis_version: version }));
}

describe('parâmetros da fila na URL', () => {
  it('usa os padrões quando os valores faltam ou são inválidos', () => {
    const defaults = { status: 'pending', page: 1, pageSize: 10 };
    expect(parseQueueQuery(null, null, null)).toEqual(defaults);
    expect(parseQueueQuery('closed', '-2', '7')).toEqual(defaults);
    expect(parseQueueQuery('all', '1.5', '1e3')).toEqual({
      ...defaults,
      status: 'all',
    });
  });

  it('omite os padrões e mantém o restante', () => {
    expect(
      queueQueryParams({ status: 'pending', page: 1, pageSize: 10 }),
    ).toEqual({ status: null, page: null, size: null });
    expect(
      queueQueryParams({ status: 'reviewed', page: 3, pageSize: 20 }),
    ).toEqual({ status: 'reviewed', page: 3, size: 20 });
  });

  it('volta para a página que contém a posição', () => {
    const pageOf = (position: string): number | undefined => {
      const context = parseQueuePosition('all', position, '20');
      return context === null ? undefined : queueQueryFromPosition(context).page;
    };
    expect(pageOf('20')).toBe(1);
    expect(pageOf('21')).toBe(2);
    expect(pageOf('abc')).toBeUndefined();
  });
});

describe('resolveNeighbors', () => {
  it('encontra anterior e próximo no meio da fila', () => {
    const offset = neighborOffset(12);
    const result = resolveNeighbors(queue('a', 'b', 'c', 'd', 'e'), offset, 30, 12, 'c');
    expect(result.position).toBe(12);
    expect(result.previous?.item.analysis_version).toBe('b');
    expect(result.previous?.position).toBe(11);
    expect(result.next?.item.analysis_version).toBe('d');
    expect(result.next?.position).toBe(13);
  });

  it('não inventa vizinhos nas pontas', () => {
    expect(resolveNeighbors(queue('a', 'b'), 0, 2, 1, 'a').previous).toBeNull();
    expect(resolveNeighbors(queue('a', 'b'), 0, 2, 2, 'b').next).toBeNull();
  });

  it('acompanha a análise quando novos itens entram antes dela', () => {
    const result = resolveNeighbors(queue('new', 'a', 'b', 'c'), 0, 4, 1, 'a');
    expect(result.position).toBe(2);
    expect(result.next?.item.analysis_version).toBe('b');
  });

  it('avança para quem ocupou a vaga quando a análise saiu do filtro', () => {
    const result = resolveNeighbors(queue('a', 'b', 'd', 'e'), 0, 4, 3, 'c');
    expect(result.position).toBeNull();
    expect(result.previous?.item.analysis_version).toBe('b');
    expect(result.next?.item.analysis_version).toBe('d');
    expect(result.next?.position).toBe(3);
  });

  it('fica sem próximo quando a última análise saiu do filtro', () => {
    const result = resolveNeighbors(queue('a', 'b'), 0, 2, 3, 'c');
    expect(result.previous?.item.analysis_version).toBe('b');
    expect(result.next).toBeNull();
  });
});
