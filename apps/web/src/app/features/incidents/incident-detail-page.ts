import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  computed,
  effect,
  inject,
  input,
  signal,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import {
  ProposalDisposition,
  RetrievalSummary,
  RetrievedCase,
} from '../../core/contracts';
import {
  EmptyState,
  ErrorBanner,
  EvidenceHighlighter,
  PageHeader,
  StatusBadge,
  analysisStatusLabel,
  analysisStatusTone,
  formatDateTime,
  jobStateLabel,
  jobStateTone,
  reviewDecisionLabel,
  reviewDecisionTone,
  shortId,
} from '../../shared/ui';
import { IncidentDetailFacade } from './incident-detail.facade';

function isRecord(value: unknown): value is Readonly<Record<string, unknown>> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isRetrievedCase(value: unknown): value is RetrievedCase {
  if (!isRecord(value)) {
    return false;
  }
  return (
    typeof value['report_id'] === 'string' &&
    value['report_id'].trim().length > 0
  );
}

function extractRetrievedCases(
  retrieval: RetrievalSummary | null | undefined,
): readonly RetrievedCase[] {
  if (retrieval === null || retrieval === undefined) {
    return [];
  }
  const rawCases: unknown = retrieval.cases;
  if (!Array.isArray(rawCases)) {
    return [];
  }
  return rawCases.filter(isRetrievedCase);
}

function extractRetrievalIndexNote(
  retrieval: RetrievalSummary | null | undefined,
): string | null {
  if (retrieval === null || retrieval === undefined) {
    return null;
  }
  const indexInfo = retrieval.index;
  if (!isRecord(indexInfo)) {
    return null;
  }
  const mode = indexInfo['mode'];
  const status = indexInfo['status'];
  const name = indexInfo['name'];
  const parts: string[] = [];
  if (typeof name === 'string' && name.trim().length > 0) {
    parts.push(name.trim());
  }
  if (typeof mode === 'string' && mode.trim().length > 0) {
    parts.push(mode.trim());
  }
  if (typeof status === 'string' && status.trim().length > 0) {
    parts.push(status.trim());
  }
  return parts.length > 0 ? parts.join(' · ') : null;
}

function formatDispositionLabel(disposition: ProposalDisposition): string {
  switch (disposition) {
    case 'determined':
      return 'Determinada';
    case 'ambiguous':
      return 'Ambígua';
    case 'insufficient_evidence':
      return 'Evidência insuficiente';
  }
}

@Component({
  selector: 'hz-incident-detail-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  providers: [IncidentDetailFacade],
  imports: [
    RouterLink,
    PageHeader,
    StatusBadge,
    ErrorBanner,
    EmptyState,
    EvidenceHighlighter,
  ],
  template: `
    <nav aria-label="Navegação estrutural" class="mb-4">
      <a
        routerLink="/incidents"
        class="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 transition hover:text-brand-700"
      >
        <svg class="h-3.5 w-3.5" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
          <path fill-rule="evenodd" d="M17 10a.75.75 0 0 1-.75.75H5.612l4.158 3.96a.75.75 0 1 1-1.04 1.08l-5.5-5.25a.75.75 0 0 1 0-1.08l5.5-5.25a.75.75 0 1 1 1.04 1.08L5.612 9.25H16.25A.75.75 0 0 1 17 10Z" clip-rule="evenodd" />
        </svg>
        <span>Voltar para Incidentes</span>
      </a>
    </nav>

    <hz-page-header
      [eyebrow]="headerEyebrow()"
      [title]="facade.incident()?.report_id ?? reportId()"
      subtitle="Inspecione a narrativa original verificável, a saída imutável do motor de análise, o histórico de jobs e as revisões humanas registradas."
    >
      <div actions class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          (click)="reload()"
          [disabled]="facade.loading()"
          class="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-xs transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          Atualizar
        </button>
      </div>
    </hz-page-header>

    @if (facade.error(); as errorMessage) {
      <div class="mb-6">
        <hz-error-banner
          title="Falha ao carregar o incidente"
          [message]="errorMessage"
          [showRetry]="true"
          (retry)="reload()"
        />
      </div>
    }

    @if (facade.loading() && facade.incident() === null) {
      <section class="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <div class="h-5 w-64 animate-pulse rounded bg-slate-200"></div>
        <div class="grid grid-cols-1 gap-6 xl:grid-cols-12">
          <div class="h-72 animate-pulse rounded-xl bg-slate-100 xl:col-span-6"></div>
          <div class="h-72 animate-pulse rounded-xl bg-slate-100 xl:col-span-6"></div>
        </div>
      </section>
    } @else if (facade.incident(); as detail) {
      <section
        aria-label="Agendar nova análise"
        class="mb-6 rounded-xl border border-slate-200 bg-white p-4 shadow-xs"
      >
        <div class="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 class="text-sm font-semibold text-slate-900">
              Agendar nova análise
            </h2>
            <p class="mt-0.5 text-xs text-slate-600">
              Enfileire um novo job assíncrono para uma versão da narrativa sem sobrescrever análises anteriores.
            </p>
          </div>

          <form
            class="flex flex-col gap-2.5 sm:flex-row sm:items-end"
            (submit)="handleScheduleSubmit($event)"
          >
            <label class="block space-y-1">
              <span class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Versão narrativa
              </span>
              <select
                [value]="scheduleNarrativeVersion()"
                (change)="scheduleNarrativeVersion.set(readSelectValue($event))"
                class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20 sm:w-44"
              >
                @for (narrative of detail.narratives; track narrative.narrative_version) {
                  <option [value]="narrative.narrative_version">
                    {{ narrative.narrative_version }}
                  </option>
                }
              </select>
            </label>

            <label class="block space-y-1">
              <span class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Perfil
              </span>
              <select
                [value]="scheduleProfileId()"
                (change)="scheduleProfileId.set(readSelectValue($event))"
                [disabled]="facade.profilesLoading()"
                class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20 disabled:bg-slate-100 sm:w-48"
              >
                @if (facade.profiles().length === 0) {
                  <option value="">Nenhum perfil disponível</option>
                } @else {
                  @for (profile of facade.profiles(); track profile.profile_id) {
                    <option [value]="profile.profile_id">
                      {{ profile.profile_id }}
                    </option>
                  }
                }
              </select>
            </label>

            <button
              type="submit"
              [disabled]="!canSchedule()"
              class="inline-flex shrink-0 items-center justify-center rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              @if (facade.scheduling()) {
                <span>Agendando...</span>
              } @else {
                <span>Agendar análise</span>
              }
            </button>
          </form>
        </div>

        @if (facade.scheduleError(); as scheduleErr) {
          <div class="mt-3">
            <hz-error-banner
              title="Não foi possível agendar a análise"
              [message]="scheduleErr"
            />
          </div>
        }

        @if (facade.activeJob(); as job) {
          <div class="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs">
            <div class="flex flex-wrap items-center gap-2">
              <span class="font-semibold text-slate-700">Job recente:</span>
              <span class="font-mono text-slate-900">{{ formatShortId(job.job_id) }}</span>
              <hz-status-badge
                [label]="formatJobState(job.state)"
                [tone]="resolveJobTone(job.state)"
                [dot]="true"
              />
              <span class="font-mono text-slate-600">
                {{ job.profile_id }} · {{ job.attempt_count }}/{{ job.max_attempts }} tent.
              </span>
            </div>
            @if (facade.polling()) {
              <span class="inline-flex items-center gap-1.5 font-medium text-brand-700">
                <span class="h-2 w-2 animate-pulse rounded-full bg-brand-600" aria-hidden="true"></span>
                Aguardando conclusão do worker...
              </span>
            }
          </div>
        }
      </section>

      <div class="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div class="space-y-6 xl:col-span-6">
          <section class="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <div class="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h2 class="text-sm font-bold tracking-tight text-slate-950">
                Relato e evidências textuais
              </h2>
              @if (facade.activeQuote()) {
                <button
                  type="button"
                  (click)="facade.clearActiveQuote()"
                  class="rounded-md border border-amber-300 bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-900 transition hover:bg-amber-100"
                >
                  Limpar trecho ativo
                </button>
              }
            </div>

            @if (detail.narratives.length > 0) {
              <div
                role="tablist"
                aria-label="Versões da narrativa"
                class="mb-4 flex flex-wrap gap-2"
              >
                @for (narrative of detail.narratives; track narrative.narrative_version) {
                  <button
                    type="button"
                    role="tab"
                    [attr.aria-selected]="facade.selectedNarrative()?.narrative_version === narrative.narrative_version"
                    (click)="facade.selectNarrativeVersion(narrative.narrative_version)"
                    [class]="
                      facade.selectedNarrative()?.narrative_version === narrative.narrative_version
                        ? 'rounded-lg bg-cockpit-900 px-3 py-1.5 font-mono text-xs font-semibold text-white shadow-xs'
                        : 'rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs font-medium text-slate-700 transition hover:bg-slate-100'
                    "
                  >
                    {{ narrative.narrative_version }}
                  </button>
                }
              </div>
            }

            @if (facade.selectedNarrative(); as narrative) {
              <dl class="mb-4 grid grid-cols-1 gap-2 rounded-lg border border-slate-200 bg-slate-50/80 p-3 text-xs sm:grid-cols-2">
                <div>
                  <dt class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Revisão da fonte
                  </dt>
                  <dd class="mt-0.5 font-mono text-slate-800">
                    {{ narrative.source_revision }}
                  </dd>
                </div>
                <div>
                  <dt class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Grupo
                  </dt>
                  <dd class="mt-0.5 font-mono text-slate-800">
                    {{ narrative.group_id }}
                  </dd>
                </div>
                <div class="sm:col-span-2">
                  <dt class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    SHA-256 da narrativa
                  </dt>
                  <dd class="mt-0.5 break-all font-mono text-[11px] text-slate-700">
                    {{ narrative.narrative_sha256 }}
                  </dd>
                </div>
              </dl>

              @if (narrativeAnalysisMismatch()) {
                <div
                  role="status"
                  class="mb-4 rounded-lg border border-amber-300 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-950"
                >
                  A versão visualizada (<span class="font-mono font-semibold">{{ narrative.narrative_version }}</span>) difere da versão referenciada pela análise selecionada (<span class="font-mono font-semibold">{{ facade.selectedAnalysis()?.narrative_version }}</span>).
                </div>
              }

              <hz-evidence-highlighter
                [narrative]="narrative.narrative"
                [evidences]="facade.allEvidences()"
                [activeQuote]="facade.activeQuote()"
                emptyMessage="Nenhuma evidência textual publicada para a análise selecionada."
              />
            } @else {
              <hz-empty-state
                title="Nenhuma narrativa disponível"
                description="Este incidente ainda não possui narrativa cadastrada."
              />
            }
          </section>
        </div>

        <div class="space-y-6 xl:col-span-6">
          @if (detail.analyses.length === 0) {
            <hz-empty-state
              title="Nenhuma análise publicada"
              description="Agende uma análise acima usando um perfil disponível para gerar classificação, fatores contribuintes e evidências."
            />
          } @else {
            @if (detail.analyses.length > 1) {
              <section class="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
                <p class="mb-2.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Versões de análise ({{ detail.analyses.length }})
                </p>
                <div class="flex flex-wrap gap-2">
                  @for (analysis of detail.analyses; track analysis.analysis_version) {
                    <button
                      type="button"
                      (click)="facade.selectAnalysisVersion(analysis.analysis_version)"
                      [class]="
                        facade.selectedAnalysis()?.analysis_version === analysis.analysis_version
                          ? 'flex items-center gap-2 rounded-lg border border-brand-500 bg-brand-50 px-3 py-2 text-left text-xs shadow-xs'
                          : 'flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-left text-xs transition hover:bg-slate-50'
                      "
                    >
                      <span class="font-mono font-semibold text-slate-900">
                        {{ formatShortId(analysis.analysis_version) }}
                      </span>
                      <span class="font-mono text-[11px] text-slate-500">
                        {{ analysis.profile_id }} · {{ analysis.narrative_version }}
                      </span>
                      <hz-status-badge
                        [label]="formatAnalysisStatus(analysis.result.status)"
                        [tone]="resolveAnalysisTone(analysis.result.status)"
                      />
                    </button>
                  }
                </div>
              </section>
            }

            @if (facade.selectedAnalysis(); as analysis) {
              <section
                aria-label="Análise original do motor"
                class="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-5"
              >
                <header class="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 pb-4">
                  <div class="space-y-1">
                    <div class="flex flex-wrap items-center gap-2">
                      <h2 class="text-base font-bold tracking-tight text-slate-950">
                        Análise original do motor (imutável)
                      </h2>
                      <hz-status-badge
                        [label]="formatAnalysisStatus(analysis.result.status)"
                        [tone]="resolveAnalysisTone(analysis.result.status)"
                        [dot]="true"
                      />
                    </div>
                    <p class="text-xs text-slate-500">
                      Resultado produzido automaticamente pelo motor; nunca sobrescrito por decisões humanas.
                    </p>
                  </div>
                  <span class="rounded-full bg-slate-100 px-2.5 py-1 font-mono text-[11px] font-semibold text-slate-700 ring-1 ring-slate-200">
                    {{ formatShortId(analysis.analysis_version) }}
                  </span>
                </header>

                <dl class="grid grid-cols-2 gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs sm:grid-cols-3">
                  <div>
                    <dt class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                      Grafo
                    </dt>
                    <dd class="mt-0.5 font-mono text-slate-800">
                      {{ analysis.result.graph_version }}
                    </dd>
                  </div>
                  <div>
                    <dt class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                      Prompt
                    </dt>
                    <dd class="mt-0.5 font-mono text-slate-800">
                      {{ analysis.result.prompt_version }}
                    </dd>
                  </div>
                  <div>
                    <dt class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                      Execução
                    </dt>
                    <dd
                      class="mt-0.5 font-mono text-slate-800"
                      [title]="analysis.result.execution_id"
                    >
                      {{ formatShortId(analysis.result.execution_id) }}
                    </dd>
                  </div>
                  <div>
                    <dt class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                      Perfil
                    </dt>
                    <dd class="mt-0.5 font-mono text-slate-800">
                      {{ analysis.profile_id }}
                    </dd>
                  </div>
                  <div>
                    <dt class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                      Narrativa
                    </dt>
                    <dd class="mt-0.5 font-mono text-slate-800">
                      {{ analysis.narrative_version }}
                    </dd>
                  </div>
                  <div>
                    <dt class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                      Publicada em
                    </dt>
                    <dd class="mt-0.5 text-slate-800 tabular-nums">
                      {{ formatDate(analysis.created_at) }}
                    </dd>
                  </div>
                </dl>

                @if ((analysis.result.evidence_semantics ?? 'not_assessed') === 'not_assessed') {
                  <div
                    role="note"
                    class="rounded-lg border border-amber-300/90 bg-amber-50/90 px-3.5 py-3 text-xs text-amber-950"
                  >
                    <p class="font-semibold text-amber-950">
                      Aviso de escopo de verificação (evidence_semantics: not_assessed)
                    </p>
                    <p class="mt-1 leading-relaxed text-amber-900">
                      Correspondência textual verificada; sustentação semântica não avaliada automaticamente.
                    </p>
                  </div>
                }

                @if (analysis.result.published === null || analysis.result.status === 'review_required') {
                  <div class="rounded-xl border border-amber-300 bg-amber-50 p-4 space-y-2.5">
                    <div class="flex flex-wrap items-center justify-between gap-2">
                      <h3 class="text-xs font-bold uppercase tracking-wider text-amber-950">
                        Revisão humana requerida
                      </h3>
                      @if (analysis.result.published === null) {
                        <span class="rounded-md bg-amber-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-amber-950 ring-1 ring-amber-300">
                          published: null
                        </span>
                      }
                    </div>
                    @if (analysis.result.published === null) {
                      <p class="text-xs leading-relaxed text-amber-900">
                        A publicação automática foi retida pelo motor. Nenhuma classificação automática foi publicada para esta execução.
                      </p>
                    }
                    @if (analysis.result.review_reasons.length > 0) {
                      <div>
                        <p class="text-xs font-semibold text-amber-950">
                          Motivos de encaminhamento para revisão:
                        </p>
                        <ul class="mt-1.5 list-disc space-y-1 pl-5 text-xs text-amber-950">
                          @for (reason of analysis.result.review_reasons; track $index) {
                            <li class="font-mono break-words">{{ reason }}</li>
                          }
                        </ul>
                      </div>
                    }
                  </div>
                }

                @if (analysis.result.published; as published) {
                  <div class="space-y-4">
                    <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div class="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5">
                        <p class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                          Disposição
                        </p>
                        <p class="mt-1 text-sm font-semibold text-slate-900">
                          {{ formatDisposition(published.disposition) }}
                        </p>
                        <p class="mt-0.5 font-mono text-[11px] text-slate-500">
                          {{ published.disposition }}
                        </p>
                      </div>

                      <div class="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5">
                        <p class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                          Categoria proposta
                        </p>
                        <p class="mt-1 text-sm font-bold text-slate-950">
                          {{ published.classification?.label ?? 'Não determinada' }}
                        </p>
                      </div>
                    </div>

                    @if (published.classification; as classification) {
                      <div class="space-y-2">
                        <h3 class="text-xs font-semibold uppercase tracking-wider text-slate-500">
                          Evidências textuais da classificação
                        </h3>
                        @if (classification.evidence.length === 0) {
                          <p class="text-xs text-slate-500">
                            Nenhuma evidência textual associada à classificação.
                          </p>
                        } @else {
                          <div class="flex flex-wrap gap-2">
                            @for (ev of classification.evidence; track $index) {
                              <button
                                type="button"
                                [attr.aria-pressed]="facade.activeQuote() === ev.quote"
                                (click)="facade.toggleActiveQuote(ev.quote)"
                                [class]="
                                  facade.activeQuote() === ev.quote
                                    ? 'max-w-full rounded-lg border border-amber-600 bg-amber-200 px-3 py-1.5 text-left font-mono text-xs font-semibold text-slate-950 shadow-xs'
                                    : 'max-w-full rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-left font-mono text-xs text-slate-900 transition hover:bg-amber-100'
                                "
                              >
                                “{{ ev.quote }}”
                              </button>
                            }
                          </div>
                        }
                      </div>
                    }

                    <div class="space-y-2.5">
                      <h3 class="text-xs font-semibold uppercase tracking-wider text-slate-500">
                        Fatores contribuintes relatados ({{ published.factors.length }})
                      </h3>
                      @if (published.factors.length === 0) {
                        <p class="text-xs text-slate-500">
                          Nenhum fator contribuinte relatado nesta análise.
                        </p>
                      } @else {
                        <ul class="space-y-2.5">
                          @for (factor of published.factors; track $index) {
                            <li class="rounded-lg border border-slate-200 bg-white p-3.5 space-y-2">
                              <p class="text-sm font-medium text-slate-900">
                                {{ factor.statement }}
                              </p>
                              @if (factor.evidence.length > 0) {
                                <div class="flex flex-wrap gap-1.5">
                                  @for (ev of factor.evidence; track $index) {
                                    <button
                                      type="button"
                                      [attr.aria-pressed]="facade.activeQuote() === ev.quote"
                                      (click)="facade.toggleActiveQuote(ev.quote)"
                                      [class]="
                                        facade.activeQuote() === ev.quote
                                          ? 'max-w-full rounded-md border border-amber-600 bg-amber-200 px-2.5 py-1 text-left font-mono text-xs font-semibold text-slate-950 shadow-xs'
                                          : 'max-w-full rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-left font-mono text-xs text-slate-800 transition hover:border-amber-300 hover:bg-amber-50'
                                      "
                                    >
                                      “{{ ev.quote }}”
                                    </button>
                                  }
                                </div>
                              }
                            </li>
                          }
                        </ul>
                      }
                    </div>

                    @if (published.uncertainty_reasons.length > 0) {
                      <div class="rounded-lg border border-slate-200 bg-slate-50 p-3.5 space-y-1.5">
                        <h3 class="text-xs font-semibold uppercase tracking-wider text-slate-600">
                          Motivos de incerteza declarados
                        </h3>
                        <ul class="list-disc space-y-1 pl-5 text-xs text-slate-700">
                          @for (reason of published.uncertainty_reasons; track $index) {
                            <li>{{ reason }}</li>
                          }
                        </ul>
                      </div>
                    }
                  </div>
                }

                <div class="border-t border-slate-200 pt-4 space-y-2.5">
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <h3 class="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Casos semelhantes (retrieval)
                    </h3>
                    @if (retrievalIndexNote(); as indexNote) {
                      <span class="font-mono text-[11px] text-slate-500">
                        {{ indexNote }}
                      </span>
                    }
                  </div>

                  @if (retrievedCases().length === 0) {
                    <p class="rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-600">
                      Nenhum caso semelhante recuperado ou retrieval desabilitado para este perfil.
                    </p>
                  } @else {
                    <ul class="space-y-2">
                      @for (item of retrievedCases(); track $index) {
                        <li class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-xs">
                          <div class="space-y-0.5">
                            <a
                              [routerLink]="['/incidents', item.report_id]"
                              class="font-mono font-semibold text-slate-900 hover:text-brand-700 hover:underline"
                            >
                              {{ item.report_id }}
                            </a>
                            <div class="flex flex-wrap items-center gap-2 font-mono text-[11px] text-slate-500">
                              @if (item.narrative_version) {
                                <span>{{ item.narrative_version }}</span>
                              }
                              @if (item.group_id) {
                                <span>· {{ item.group_id }}</span>
                              }
                            </div>
                          </div>
                          @if (item.score !== undefined) {
                            <span class="rounded-full bg-white px-2.5 py-0.5 font-mono text-[11px] font-semibold text-slate-700 ring-1 ring-slate-200 tabular-nums">
                              score {{ formatScore(item.score) }}
                            </span>
                          }
                        </li>
                      }
                    </ul>
                  }
                </div>
              </section>

              <section
                aria-label="Revisões humanas registradas"
                class="rounded-xl border border-brand-200 border-t-4 border-t-brand-600 bg-white p-5 shadow-xs space-y-4"
              >
                <header class="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 pb-3.5">
                  <div class="space-y-0.5">
                    <p class="text-[11px] font-semibold uppercase tracking-widest text-brand-700">
                      Registro humano separado do motor
                    </p>
                    <h2 class="text-base font-bold tracking-tight text-slate-950">
                      Revisões humanas registradas ({{ analysis.reviews.length }})
                    </h2>
                  </div>
                  <a
                    [routerLink]="['/review-queue']"
                    [queryParams]="{ analysis: analysis.analysis_version }"
                    class="inline-flex items-center gap-1.5 rounded-lg border border-brand-200 bg-brand-50 px-3 py-1.5 text-xs font-semibold text-brand-700 transition hover:bg-brand-100"
                  >
                    Abrir na Fila de Revisão
                  </a>
                </header>

                @if (analysis.reviews.length === 0) {
                  <div class="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-5 text-center space-y-3">
                    <p class="text-sm font-semibold text-slate-900">
                      Nenhuma revisão humana registrada para esta análise
                    </p>
                    <p class="mx-auto max-w-md text-xs leading-relaxed text-slate-600">
                      As revisões humanas são registradas de forma imutável na Fila de Revisão, mantendo preservada a saída original do motor.
                    </p>
                    <div>
                      <a
                        [routerLink]="['/review-queue']"
                        [queryParams]="{ analysis: analysis.analysis_version }"
                        class="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-brand-700"
                      >
                        Abrir na Fila de Revisão
                      </a>
                    </div>
                  </div>
                } @else {
                  <ul class="space-y-3">
                    @for (review of analysis.reviews; track review.review_id) {
                      <li class="rounded-xl border border-slate-200 bg-slate-50/60 p-4 space-y-2.5">
                        <div class="flex flex-wrap items-center justify-between gap-2">
                          <div class="flex flex-wrap items-center gap-2">
                            <hz-status-badge
                              [label]="formatReviewDecision(review.decision)"
                              [tone]="resolveReviewTone(review.decision)"
                              [dot]="true"
                            />
                            @if (review.decision === 'corrected' && review.corrected_label) {
                              <span class="rounded-md bg-sky-50 px-2 py-0.5 text-xs font-semibold text-sky-900 ring-1 ring-sky-200">
                                Categoria corrigida: {{ review.corrected_label }}
                              </span>
                            }
                          </div>
                          <span class="text-xs text-slate-500 tabular-nums">
                            {{ formatDate(review.created_at) }}
                          </span>
                        </div>
                        <p class="text-sm leading-relaxed text-slate-800 whitespace-pre-wrap break-words">
                          {{ review.justification }}
                        </p>
                        <div class="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/80 pt-2 text-xs text-slate-500">
                          <span>
                            Revisor:
                            <strong class="font-mono font-semibold text-slate-800">{{ review.reviewer_id }}</strong>
                          </span>
                          <span class="font-mono text-[11px]">
                            {{ formatShortId(review.review_id) }}
                          </span>
                        </div>
                      </li>
                    }
                  </ul>
                }
              </section>
            }
          }
        </div>
      </div>

      <section
        aria-label="Histórico de jobs"
        class="mt-6 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs"
      >
        <header class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-4">
          <div>
            <h2 class="text-sm font-bold tracking-tight text-slate-950">
              Histórico de jobs ({{ detail.jobs.length }})
            </h2>
            <p class="text-xs text-slate-500">
              Execuções assíncronas registradas para este incidente.
            </p>
          </div>
        </header>

        @if (detail.jobs.length === 0) {
          <div class="px-5 py-6 text-xs text-slate-600">
            Nenhum job de análise foi agendado para este incidente.
          </div>
        } @else {
          <div class="overflow-x-auto">
            <table class="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead class="bg-slate-50 font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th scope="col" class="px-4 py-3">Job</th>
                  <th scope="col" class="px-4 py-3">Versão narrativa</th>
                  <th scope="col" class="px-4 py-3">Perfil</th>
                  <th scope="col" class="px-4 py-3">Estado</th>
                  <th scope="col" class="px-4 py-3">Tentativas</th>
                  <th scope="col" class="px-4 py-3">Último erro</th>
                  <th scope="col" class="px-4 py-3">Atualizado em</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100 bg-white">
                @for (job of detail.jobs; track job.job_id) {
                  <tr class="hover:bg-slate-50/70">
                    <td class="whitespace-nowrap px-4 py-3 font-mono font-semibold text-slate-900" [title]="job.job_id">
                      {{ formatShortId(job.job_id) }}
                    </td>
                    <td class="whitespace-nowrap px-4 py-3 font-mono text-slate-700">
                      {{ job.narrative_version }}
                    </td>
                    <td class="whitespace-nowrap px-4 py-3 font-mono text-slate-700">
                      {{ job.profile_id }}
                    </td>
                    <td class="whitespace-nowrap px-4 py-3">
                      <hz-status-badge
                        [label]="formatJobState(job.state)"
                        [tone]="resolveJobTone(job.state)"
                        [dot]="true"
                      />
                    </td>
                    <td class="whitespace-nowrap px-4 py-3 font-mono tabular-nums text-slate-700">
                      {{ job.attempt_count }}/{{ job.max_attempts }}
                    </td>
                    <td class="max-w-xs px-4 py-3 font-mono text-rose-700 break-words">
                      {{ job.last_error ?? '—' }}
                    </td>
                    <td class="whitespace-nowrap px-4 py-3 text-slate-600 tabular-nums">
                      {{ formatDate(job.updated_at) }}
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        }
      </section>
    }
  `,
})
export class IncidentDetailPage implements OnInit {
  readonly reportId = input.required<string>();

  protected readonly facade = inject(IncidentDetailFacade);
  protected readonly scheduleNarrativeVersion = signal('');
  protected readonly scheduleProfileId = signal('');

  protected readonly headerEyebrow = computed(() => {
    const acn = this.facade.incident()?.acn;
    return acn !== undefined ? `Incidente · ACN ${acn}` : 'Detalhe do incidente';
  });

  protected readonly narrativeAnalysisMismatch = computed(() => {
    const narrative = this.facade.selectedNarrative();
    const analysis = this.facade.selectedAnalysis();
    if (narrative === null || analysis === null) {
      return false;
    }
    return narrative.narrative_version !== analysis.narrative_version;
  });

  protected readonly retrievedCases = computed(() =>
    extractRetrievedCases(this.facade.selectedAnalysis()?.result.retrieval),
  );

  protected readonly retrievalIndexNote = computed(() =>
    extractRetrievalIndexNote(this.facade.selectedAnalysis()?.result.retrieval),
  );

  protected readonly canSchedule = computed(
    () =>
      !this.facade.scheduling() &&
      this.scheduleNarrativeVersion().trim().length > 0 &&
      this.scheduleProfileId().trim().length > 0,
  );

  constructor() {
    effect(() => {
      const id = this.reportId();
      if (id.trim().length > 0) {
        this.facade.load(id);
      }
    });

    effect(() => {
      const detail = this.facade.incident();
      const selectedVersion = this.facade.selectedNarrative()?.narrative_version;
      if (detail === null || detail.narratives.length === 0) {
        return;
      }
      const current = this.scheduleNarrativeVersion();
      const exists = detail.narratives.some(
        (item) => item.narrative_version === current,
      );
      if (!exists) {
        this.scheduleNarrativeVersion.set(
          selectedVersion ?? detail.narratives[0]?.narrative_version ?? '',
        );
      }
    });

    effect(() => {
      const profiles = this.facade.profiles();
      if (this.scheduleProfileId() === '' && profiles.length > 0) {
        const preferred =
          profiles.find((item) => item.profile_id === 'deterministic.v1') ??
          profiles[0];
        if (preferred !== undefined) {
          this.scheduleProfileId.set(preferred.profile_id);
        }
      }
    });
  }

  ngOnInit(): void {
    this.facade.loadProfiles();
  }

  protected reload(): void {
    this.facade.load(this.reportId());
  }

  protected handleScheduleSubmit(event: Event): void {
    event.preventDefault();
    if (!this.canSchedule()) {
      return;
    }
    void this.facade.scheduleAnalysis(
      this.scheduleNarrativeVersion().trim(),
      this.scheduleProfileId().trim(),
    );
  }

  protected readSelectValue(event: Event): string {
    const target = event.target;
    return target instanceof HTMLSelectElement ? target.value : '';
  }

  protected formatScore(score: number): string {
    return Number.isFinite(score) ? score.toFixed(3) : '—';
  }

  protected formatDisposition = formatDispositionLabel;
  protected formatJobState = jobStateLabel;
  protected resolveJobTone = jobStateTone;
  protected formatAnalysisStatus = analysisStatusLabel;
  protected resolveAnalysisTone = analysisStatusTone;
  protected formatReviewDecision = reviewDecisionLabel;
  protected resolveReviewTone = reviewDecisionTone;
  protected formatDate = formatDateTime;
  protected formatShortId = shortId;
}
