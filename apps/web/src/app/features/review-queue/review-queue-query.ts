import { Params } from '@angular/router';
import { ReviewQueueItem, ReviewQueueStatusFilter } from '../../core/contracts';

export const PAGE_SIZE_OPTIONS: readonly number[] = [10, 20, 50];
const DEFAULT_PAGE_SIZE = 10;

export interface ReviewQueueQuery {
  readonly status: ReviewQueueStatusFilter;
  readonly page: number;
  readonly pageSize: number;
}

/** Posição de um relatório dentro do filtro de onde ele foi aberto. */
export interface ReviewQueuePosition {
  readonly status: ReviewQueueStatusFilter;
  readonly position: number;
  readonly pageSize: number;
}

export interface ReviewNeighbor {
  readonly item: ReviewQueueItem;
  readonly position: number;
}

export interface ReviewNeighbors {
  /** Nulo quando a análise saiu do filtro, por exemplo depois de ser revisada. */
  readonly position: number | null;
  readonly total: number;
  readonly previous: ReviewNeighbor | null;
  readonly next: ReviewNeighbor | null;
}

function parsePositive(raw: string | null | undefined): number | null {
  return raw !== null && raw !== undefined && /^[1-9]\d{0,8}$/.test(raw)
    ? Number(raw)
    : null;
}

export function parseStatus(
  raw: string | null | undefined,
): ReviewQueueStatusFilter {
  return raw === 'reviewed' || raw === 'all' ? raw : 'pending';
}

function parsePageSize(raw: string | null | undefined): number {
  const size = parsePositive(raw);
  return size !== null && PAGE_SIZE_OPTIONS.includes(size)
    ? size
    : DEFAULT_PAGE_SIZE;
}

export function parseQueueQuery(
  status: string | null | undefined,
  page: string | null | undefined,
  size: string | null | undefined,
): ReviewQueueQuery {
  return {
    status: parseStatus(status),
    page: parsePositive(page) ?? 1,
    pageSize: parsePageSize(size),
  };
}

export function parseQueuePosition(
  status: string | null | undefined,
  position: string | null | undefined,
  size: string | null | undefined,
): ReviewQueuePosition | null {
  const parsed = parsePositive(position);
  return parsed === null
    ? null
    : {
        status: parseStatus(status),
        position: parsed,
        pageSize: parsePageSize(size),
      };
}

/** Valores padrão ficam fora da URL. */
export function queueQueryParams(query: ReviewQueueQuery): Params {
  return {
    status: query.status === 'pending' ? null : query.status,
    page: query.page === 1 ? null : query.page,
    size: query.pageSize === DEFAULT_PAGE_SIZE ? null : query.pageSize,
  };
}

export function positionQueryParams(context: ReviewQueuePosition): Params {
  return {
    status: context.status === 'pending' ? null : context.status,
    pos: context.position,
    size: context.pageSize === DEFAULT_PAGE_SIZE ? null : context.pageSize,
  };
}

export function queueQueryFromPosition(
  context: ReviewQueuePosition,
): ReviewQueueQuery {
  return {
    status: context.status,
    page: Math.ceil(context.position / context.pageSize),
    pageSize: context.pageSize,
  };
}

/** A janela cobre dois itens de cada lado para tolerar a fila mudar durante a leitura. */
export const NEIGHBOR_WINDOW = 5;

export function neighborOffset(position: number): number {
  return Math.max(0, position - 3);
}

export function resolveNeighbors(
  items: readonly ReviewQueueItem[],
  offset: number,
  total: number,
  position: number,
  analysisVersion: string,
): ReviewNeighbors {
  const at = (index: number): ReviewNeighbor | null => {
    const item = items[index];
    return item === undefined ? null : { item, position: offset + index + 1 };
  };
  const current = items.findIndex(
    (item) => item.analysis_version === analysisVersion,
  );
  if (current !== -1) {
    return {
      position: offset + current + 1,
      total,
      previous: at(current - 1),
      next: at(current + 1),
    };
  }
  // Fora do filtro, quem vinha depois ocupa agora a posição da análise.
  const vacated = position - 1 - offset;
  return {
    position: null,
    total,
    previous: at(vacated - 1),
    next: at(vacated),
  };
}
