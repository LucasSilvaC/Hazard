import { HttpErrorResponse } from '@angular/common/http';
import { ApiErrorEnvelope } from '../contracts';

export class ApiError extends Error {
  readonly status: number;
  readonly detail: string | null;

  constructor(status: number, message: string, detail: string | null = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

function isApiErrorEnvelope(value: unknown): value is ApiErrorEnvelope {
  if (typeof value !== 'object' || value === null || !('error' in value)) {
    return false;
  }
  return typeof value.error === 'string' && value.error.trim().length > 0;
}

function extractApiDetail(body: unknown): string | null {
  if (isApiErrorEnvelope(body)) {
    return body.error.trim();
  }
  if (typeof body === 'string') {
    const trimmed = body.trim();
    if (trimmed.length === 0) {
      return null;
    }
    try {
      const parsed: unknown = JSON.parse(trimmed);
      if (isApiErrorEnvelope(parsed)) {
        return parsed.error.trim();
      }
    } catch {
      return null;
    }
  }
  return null;
}

function formatHttpMessage(status: number, detail: string | null): string {
  switch (status) {
    case 0:
      return 'Não foi possível conectar à API do Hazard. Verifique se o servidor local está em execução.';
    case 400:
      return detail
        ? `Dados inválidos: ${detail}`
        : 'Os dados enviados são inválidos.';
    case 404:
      return detail
        ? `Registro não encontrado: ${detail}`
        : 'O registro solicitado não foi encontrado.';
    case 409:
      return detail
        ? `Conflito de registro: ${detail}`
        : 'Conflito com um relato ou versão já existente.';
    case 413:
      return detail
        ? `Conteúdo acima do limite permitido: ${detail}`
        : 'O conteúdo enviado excede o tamanho máximo permitido.';
    case 415:
      return detail
        ? `Tipo de mídia não suportado: ${detail}`
        : 'Tipo de conteúdo não suportado pela API.';
    case 503:
      return detail
        ? `Serviço temporariamente indisponível: ${detail}`
        : 'API ou banco de dados temporariamente indisponível.';
    default:
      if (status >= 500) {
        return detail
          ? `Falha interna na API: ${detail}`
          : 'Ocorreu uma falha interna ao processar a requisição.';
      }
      return detail ?? 'Erro inesperado ao comunicar com a API do Hazard.';
  }
}

export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) {
    return error;
  }

  if (error instanceof HttpErrorResponse) {
    const detail = extractApiDetail(error.error);
    return new ApiError(
      error.status,
      formatHttpMessage(error.status, detail),
      detail,
    );
  }

  if (error instanceof Error) {
    return new ApiError(0, error.message || 'Erro inesperado na aplicação.');
  }

  return new ApiError(0, 'Erro inesperado ao comunicar com a API do Hazard.');
}
