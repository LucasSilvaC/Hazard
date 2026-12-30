import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  OnInit,
  computed,
  inject,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import {
  CreateHumanReviewRequest,
  ProposalDisposition,
  PublishedAnalysisStatus,
  ReviewQueueItem,
  ReviewQueueStatusFilter,
  TaxonomyLabel,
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
  reviewDecisionLabel,
  reviewDecisionTone,
  shortId,
} from '../../shared/ui';
import { ReviewDecisionForm } from './components/review-decision-form';
import { ReviewHistoryList } from './components/review-history-list';
import { ReviewQueueFacade } from './review-queue.facade';

interface FilterTab {
  readonly value: ReviewQueueStatusFilter;
  readonly label: string;
}

const FILTER_TABS: readonly FilterTab[] = [
  { value: 'pending', label: 'Pendentes' },
  { value: 'reviewed', label: 'Revisadas' },
  { value: 'all', label: 'Todas' },
];

@Component({
  selector: 'hz-review-queue-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  providers: [ReviewQueueFacade],
  imports: [
    RouterLink,
    PageHeader,
    StatusBadge,
    EmptyState,
    ErrorBanner,
    EvidenceHighlighter,
    ReviewDecisionForm,
    ReviewHistoryList,
  ],
  template: `
    <hz-page-header
      eyebrow="Revisão humana e auditoria"
      title="Fila de Revisão"
      subtitle="Análises priorizadas por necessidade de revisão humana. Compare a narrativa verificável com a saída original do motor e registre decisões imutáveis."
    >
      <div actions class="flex flex-wrap items-center gap-2">
        <div
          role="group"
          aria-label="Filtrar fila de revisão"
          class="inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-xs"
        >
          @for (tab of filterTabs; track tab.value) {
            <button
              type="button"
              (click)="facade.setStatusFilter(tab.value)"
              [attr.aria-pressed]="facade.statusFilter() === tab.value"
              [class]="
                facade.statusFilter() === tab.value
                  ? 'rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white transition'
                  : 'rounded-lg px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900'
              "
            >
              {{ tab.label }}
            </button>
          }
        </div>

        <button
          type="button"
          (click)="facade.refresh()"
          [disabled]="facade.loading()"
          class="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-xs transition hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-brand-500/40 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <svg
            [class]="facade.loading() ? 'h-3.5 w-3.5 animate-spin' : 'h-3.5 w-3.5'"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            aria-hidden="true"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0 3.181 3.183a8.25 8.25 0 0 0 13.803-3.7M4.031 9.865a8.25 8.25 0 0 1 13.803-3.7l3.181 3.182m0-4.991v4.99"
            />
          </svg>
          <span>Atualizar</span>
        </button>
      </div>
    </hz-page-header>

    <div class="grid grid-cols-1 items-start gap-6 lg:grid-cols-12">
      <section aria-label="Lista priorizada de análises" class="space-y-3 lg:col-span-4">
        <div class="flex items-center justify-between px-1">
          <p class="text-xs font-semibold uppercase tracking-wider text-slate-500">
            {{ queueHeading() }}
          </p>
          <span class="rounded-full bg-slate-200/80 px-2.5 py-0.5 font-mono text-xs font-semibold text-slate-700">
            {{ facade.total() }}
          </span>
        </div>

        @if (facade.error(); as errorMessage) {
          <hz-error-banner
            title="Falha ao carregar fila de revisão"
            [message]="errorMessage"
            [showRetry]="true"
            (retry)="facade.refresh()"
          />
        }

        @if (facade.loading() && facade.items().length === 0) {
          <div class="space-y-3" aria-busy="true" aria-label="Carregando fila de revisão">
            @for (slot of skeletonSlots; track slot) {
              <div class="animate-pulse rounded-2xl border border-slate-200 bg-white p-4">
                <div class="flex items-center justify-between gap-2">
                  <div class="h-5 w-32 rounded-full bg-slate-200"></div>
                  <div class="h-4 w-16 rounded bg-slate-200"></div>
                </div>
                <div class="mt-3 h-4 w-44 rounded bg-slate-200"></div>
                <div class="mt-2 space-y-1.5">
                  <div class="h-3 w-full rounded bg-slate-100"></div>
                  <div class="h-3 w-5/6 rounded bg-slate-100"></div>
                </div>
              </div>
            }
          </div>
        } @else if (!facade.error() && facade.items().length === 0) {
          <hz-empty-state
            [title]="emptyTitle()"
            [description]="emptyDescription()"
          >
            <a
              routerLink="/incidents"
              class="inline-flex items-center justify-center rounded-xl bg-brand-600 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-brand-700"
            >
              Explorar incidentes
            </a>
          </hz-empty-state>
        } @else {
          <ul class="space-y-2.5">
            @for (item of facade.items(); track item.analysis_version) {
              <li>
                <button
                  type="button"
                  (click)="facade.selectItem(item)"
                  [attr.aria-current]="isSelected(item) ? 'true' : null"
                  [class]="queueCardClasses(item)"
                >
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <hz-status-badge
                      [label]="queuePriorityLabel(item.analysis_status)"
                      [tone]="analysisTone(item.analysis_status)"
                      [dot]="true"
                    />
                    <span class="font-mono text-[11px] text-slate-500">
                      {{ formatTimestamp(item.created_at) }}
                    </span>
                  </div>

                  <div class="mt-2.5 flex flex-wrap items-baseline justify-between gap-x-2 gap-y-1">
                    <p class="truncate text-sm font-semibold text-slate-950">
                      {{ item.report_id }}
                    </p>
                    <span class="font-mono text-xs text-slate-500">
                      ACN {{ item.acn }}
                    </span>
                  </div>

                  <p class="mt-2 line-clamp-3 text-xs leading-relaxed text-slate-600">
                    {{ item.narrative_excerpt }}
                  </p>

                  @if (item.classification_label) {
                    <div class="mt-2.5">
                      <span class="inline-flex items-center rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700 ring-1 ring-inset ring-slate-200">
                        {{ item.classification_label }}
                      </span>
                    </div>
                  }

                  @if (item.review_reasons.length > 0) {
                    <div class="mt-2.5 rounded-lg border border-amber-200/90 bg-amber-50/70 px-2.5 py-1.5 text-[11px] text-amber-950">
                      <span class="font-semibold">
                        {{ item.review_reasons.length }}
                        {{ item.review_reasons.length === 1 ? 'motivo de revisão' : 'motivos de revisão' }}:
                      </span>
                      <span class="ml-1 text-amber-900">
                        {{ item.review_reasons[0] }}
                      </span>
                    </div>
                  }

                  <div class="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5 text-[11px] text-slate-500">
                    <span class="font-medium text-slate-600">
                      {{ item.review_count }}
                      {{ item.review_count === 1 ? 'revisão registrada' : 'revisões registradas' }}
                    </span>
                    @if (item.latest_review) {
                      <hz-status-badge
                        [label]="decisionLabel(item.latest_review.decision)"
                        [tone]="decisionTone(item.latest_review.decision)"
                      />
                    } @else {
                      <span class="font-mono text-slate-400">
                        {{ formatShortId(item.analysis_version) }}
                      </span>
                    }
                  </div>
                </button>
              </li>
            }
          </ul>
        }
      </section>

      <section aria-label="Área de comparação e revisão humana" class="space-y-6 lg:col-span-8">
        @if (facade.detailError(); as detailErrorMessage) {
          <hz-error-banner
            title="Falha ao carregar detalhes do incidente"
            [message]="detailErrorMessage"
            [showRetry]="true"
            (retry)="facade.retryLoadDetail()"
          />
        }

        @if (facade.detailLoading() && !facade.selectedAnalysis()) {
          <div class="animate-pulse space-y-4 rounded-2xl border border-slate-200 bg-white p-6">
            <div class="h-6 w-64 rounded bg-slate-200"></div>
            <div class="h-4 w-96 rounded bg-slate-100"></div>
            <div class="h-36 w-full rounded-xl bg-slate-100"></div>
            <div class="h-44 w-full rounded-xl bg-slate-100"></div>
          </div>
        } @else if (facade.selectedAnalysis(); as analysis) {
          @if (facade.selectedIncident(); as incident) {
            <article class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div class="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div class="min-w-0 space-y-2">
                  <div class="flex flex-wrap items-center gap-2">
                    <h2 class="text-lg font-bold tracking-tight text-slate-950">
                      {{ incident.report_id }}
                    </h2>
                    <span class="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-xs font-medium text-slate-700 ring-1 ring-inset ring-slate-200">
                      ACN {{ incident.acn }}
                    </span>
                    <hz-status-badge
                      [label]="analysisLabel(analysis.result.status)"
                      [tone]="analysisTone(analysis.result.status)"
                      [dot]="true"
                    />
                  </div>
                  <dl class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-600">
                    <div>
                      <dt class="inline text-slate-500">Narrativa:</dt>
                      <dd class="ml-1 inline font-mono font-medium text-slate-800">
                        {{ analysis.narrative_version }}
                      </dd>
                    </div>
                    <div>
                      <dt class="inline text-slate-500">Perfil:</dt>
                      <dd class="ml-1 inline font-mono font-medium text-slate-800">
                        {{ analysis.profile_id }}
                      </dd>
                    </div>
                    <div>
                      <dt class="inline text-slate-500">Análise:</dt>
                      <dd
                        [title]="analysis.analysis_version"
                        class="ml-1 inline font-mono font-medium text-slate-800"
                      >
                        {{ formatShortId(analysis.analysis_version) }}
                      </dd>
                    </div>
                    <div>
                      <dt class="inline text-slate-500">Publicada em:</dt>
                      <dd class="ml-1 inline font-medium text-slate-800">
                        {{ formatTimestamp(analysis.created_at) }}
                      </dd>
                    </div>
                  </dl>
                </div>

                <a
                  [routerLink]="['/incidents', incident.report_id]"
                  class="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 shadow-xs transition hover:bg-slate-50"
                >
                  <span>Ver incidente completo</span>
                  <svg
                    class="h-3.5 w-3.5"
                    viewBox="0 0 20 20"
                    fill="currentColor"
                    aria-hidden="true"
                  >
                    <path
                      fill-rule="evenodd"
                      d="M5.22 14.78a.75.75 0 0 0 1.06 0l7.22-7.22v5.69a.75.75 0 0 0 1.5 0v-7.5a.75.75 0 0 0-.75-.75h-7.5a.75.75 0 0 0 0 1.5h5.69l-7.22 7.22a.75.75 0 0 0 0 1.06Z"
                      clip-rule="evenodd"
                    />
                  </svg>
                </a>
              </div>
            </article>

            <article class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 class="text-base font-semibold text-slate-950">
                    Narrativa original e evidências verificáveis
                  </h3>
                  <p class="text-xs text-slate-500">
                    Clique em qualquer trecho citado abaixo na análise do motor para destacar a ocorrência exata no relato.
                  </p>
                </div>
                @if (facade.selectedNarrative(); as narrative) {
                  <span
                    [title]="narrative.narrative_sha256"
                    class="rounded-md bg-slate-100 px-2 py-1 font-mono text-[11px] text-slate-600"
                  >
                    SHA-256 {{ formatShortId(narrative.narrative_sha256, 12) }}
                  </span>
                }
              </div>

              @if (facade.selectedNarrative(); as narrative) {
                <hz-evidence-highlighter
                  [narrative]="narrative.narrative"
                  [evidences]="facade.evidences()"
                  [activeQuote]="facade.activeQuote()"
                  emptyMessage="Esta versão da análise não publicou trechos de evidência textual vinculados à narrativa."
                />
              } @else {
                <div class="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-950">
                  A versão de narrativa <span class="font-mono font-semibold">{{ analysis.narrative_version }}</span> não foi localizada nos dados do incidente.
                </div>
              }
            </article>

            <article class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-5">
              <div class="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
                <div>
                  <div class="flex flex-wrap items-center gap-2">
                    <h3 class="text-base font-semibold text-slate-950">
                      Análise original do motor (preservada)
                    </h3>
                    <span class="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-slate-600">
                      Imutável
                    </span>
                  </div>
                  <p class="mt-0.5 text-xs text-slate-500">
                    Saída versionada produzida pelo motor de análise, mantida separada de qualquer decisão humana.
                  </p>
                </div>
                <hz-status-badge
                  [label]="analysisLabel(analysis.result.status)"
                  [tone]="analysisTone(analysis.result.status)"
                  [dot]="true"
                />
              </div>

              @if ((analysis.result.evidence_semantics ?? 'not_assessed') === 'not_assessed') {
                <div class="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs leading-relaxed text-slate-700">
                  <span class="font-semibold text-slate-900">
                    Semântica da evidência não avaliada automaticamente
                  </span>
                  <span class="ml-1 font-mono text-[11px] text-slate-500">
                    (evidence_semantics: not_assessed)
                  </span>
                  — confirme diretamente na narrativa acima se os trechos citados sustentam a classificação e os fatores relatados.
                </div>
              }

              @if (analysis.result.review_reasons.length > 0) {
                <div class="rounded-xl border border-amber-300 bg-amber-50/80 px-4 py-3.5 text-xs text-amber-950">
                  <p class="font-semibold text-amber-950">
                    Motivos de encaminhamento para revisão
                  </p>
                  <ul class="mt-2 list-disc space-y-1 pl-5 text-amber-900">
                    @for (reason of analysis.result.review_reasons; track $index) {
                      <li>{{ reason }}</li>
                    }
                  </ul>
                </div>
              }

              @if (analysis.result.published; as published) {
                <div class="space-y-5">
                  <div class="rounded-xl border border-slate-200 bg-slate-50/60 p-4 space-y-3">
                    <div class="flex flex-wrap items-center justify-between gap-2">
                      <span class="text-xs font-semibold uppercase tracking-wider text-slate-500">
                        Categoria proposta pelo motor
                      </span>
                      <span class="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-medium text-slate-700 ring-1 ring-inset ring-slate-200">
                        Disposição: {{ dispositionLabel(published.disposition) }}
                      </span>
                    </div>

                    @if (published.classification; as classification) {
                      <p class="text-lg font-bold text-slate-950">
                        {{ classification.label }}
                      </p>

                      @if (classification.evidence.length > 0) {
                        <div class="space-y-1.5">
                          <p class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                            Evidências textuais da categoria
                          </p>
                          <div class="flex flex-wrap gap-2">
                            @for (ev of classification.evidence; track $index) {
                              <button
                                type="button"
                                (click)="facade.toggleActiveQuote(ev.quote)"
                                [attr.aria-pressed]="facade.activeQuote() === ev.quote"
                                [class]="evidenceChipClasses(ev.quote)"
                              >
                                “{{ ev.quote }}”
                              </button>
                            }
                          </div>
                        </div>
                      } @else {
                        <p class="text-xs text-slate-500">
                          Nenhuma evidência textual vinculada à categoria.
                        </p>
                      }
                    } @else {
                      <p class="text-sm text-slate-600">
                        Nenhuma categoria publicada para esta análise.
                      </p>
                    }
                  </div>

                  <div class="space-y-3">
                    <h4 class="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Fatores contribuintes relatados ({{ published.factors.length }})
                    </h4>

                    @if (published.factors.length === 0) {
                      <p class="rounded-xl border border-slate-200 bg-slate-50/60 px-4 py-3 text-xs text-slate-600">
                        Nenhum fator contribuinte publicado pelo motor nesta versão.
                      </p>
                    } @else {
                      <ul class="space-y-3">
                        @for (factor of published.factors; track $index) {
                          <li class="rounded-xl border border-slate-200 bg-white p-4 space-y-2.5">
                            <p class="text-sm font-medium text-slate-900">
                              {{ factor.statement }}
                            </p>
                            @if (factor.evidence.length > 0) {
                              <div class="flex flex-wrap gap-2">
                                @for (ev of factor.evidence; track $index) {
                                  <button
                                    type="button"
                                    (click)="facade.toggleActiveQuote(ev.quote)"
                                    [attr.aria-pressed]="facade.activeQuote() === ev.quote"
                                    [class]="evidenceChipClasses(ev.quote)"
                                  >
                                    “{{ ev.quote }}”
                                  </button>
                                }
                              </div>
                            } @else {
                              <p class="text-xs text-slate-500">
                                Sem evidência textual associada.
                              </p>
                            }
                          </li>
                        }
                      </ul>
                    }
                  </div>

                  @if (published.uncertainty_reasons.length > 0) {
                    <div class="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-700">
                      <p class="font-semibold text-slate-900">
                        Motivos de incerteza registrados na proposta
                      </p>
                      <ul class="mt-1.5 list-disc space-y-1 pl-5">
                        @for (reason of published.uncertainty_reasons; track $index) {
                          <li>{{ reason }}</li>
                        }
                      </ul>
                    </div>
                  }
                </div>
              } @else {
                <div class="rounded-xl border border-slate-200 bg-slate-50 px-4 py-4 text-sm text-slate-700">
                  O motor não publicou proposta de classificação ou fatores para esta análise, encaminhando o relato diretamente para avaliação humana.
                </div>
              }

              <div class="flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-slate-100 pt-3 font-mono text-[11px] text-slate-500">
                <span>Grafo: {{ analysis.result.graph_version }}</span>
                <span>Prompt: {{ analysis.result.prompt_version }}</span>
                <span [title]="analysis.result.execution_id">
                  Execução: {{ formatShortId(analysis.result.execution_id) }}
                </span>
              </div>
            </article>

            <article class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
              <div>
                <h3 class="text-base font-semibold text-slate-950">
                  Decisão de revisão humana
                </h3>
                <p class="mt-0.5 text-xs text-slate-500">
                  Registre sua avaliação operacional para esta versão da análise.
                </p>
              </div>

              @if (facade.lastSubmittedReview(); as submittedReview) {
                <div
                  role="status"
                  class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-950"
                >
                  <div class="flex items-center gap-2.5">
                    <span class="h-2.5 w-2.5 shrink-0 rounded-full bg-emerald-600" aria-hidden="true"></span>
                    <p class="font-medium">
                      Revisão registrada com sucesso. A análise original permanece preservada.
                    </p>
                  </div>
                  <div class="flex items-center gap-2">
                    <hz-status-badge
                      [label]="decisionLabel(submittedReview.decision)"
                      [tone]="decisionTone(submittedReview.decision)"
                    />
                    <span class="font-mono text-xs text-emerald-800">
                      #{{ formatShortId(submittedReview.review_id) }}
                    </span>
                  </div>
                </div>
              }

              @if (facade.submitError(); as submitErrorMessage) {
                <hz-error-banner
                  title="Falha ao registrar revisão humana"
                  [message]="submitErrorMessage"
                />
              }

              <hz-review-decision-form
                [submitting]="facade.submitting()"
                [currentClassification]="currentClassification()"
                [resetTrigger]="facade.lastSubmittedReview()?.review_id ?? null"
                (submitted)="onSubmitReview($event)"
              />
            </article>

            <article class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 class="text-base font-semibold text-slate-950">
                    Histórico de revisões registradas
                  </h3>
                  <p class="mt-0.5 text-xs text-slate-500">
                    Trilha de auditoria imutável vinculada a esta versão da análise.
                  </p>
                </div>
                <span class="rounded-full bg-slate-100 px-2.5 py-0.5 font-mono text-xs font-semibold text-slate-700">
                  {{ analysis.reviews.length }}
                </span>
              </div>

              <hz-review-history-list [reviews]="analysis.reviews" />
            </article>
          }
        } @else if (!facade.detailError()) {
          <hz-empty-state
            title="Selecione uma análise na fila"
            description="Escolha um item à esquerda para inspecionar a narrativa original, as evidências citadas pelo motor e registrar uma revisão humana."
          />
        }
      </section>
    </div>
  `,
})
export class ReviewQueuePage implements OnInit {
  protected readonly facade = inject(ReviewQueueFacade);
  private readonly route = inject(ActivatedRoute);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly filterTabs = FILTER_TABS;
  protected readonly skeletonSlots = [1, 2, 3];

  protected readonly analysisLabel = analysisStatusLabel;
  protected readonly analysisTone = analysisStatusTone;
  protected readonly decisionLabel = reviewDecisionLabel;
  protected readonly decisionTone = reviewDecisionTone;
  protected readonly formatTimestamp = formatDateTime;
  protected readonly formatShortId = shortId;

  protected readonly currentClassification = computed<TaxonomyLabel | null>(
    () =>
      this.facade.selectedAnalysis()?.result.published?.classification?.label ??
      null,
  );

  protected readonly queueHeading = computed(() => {
    switch (this.facade.statusFilter()) {
      case 'pending':
        return 'Análises pendentes';
      case 'reviewed':
        return 'Análises revisadas';
      default:
        return 'Todas as análises';
    }
  });

  protected readonly emptyTitle = computed(() => {
    switch (this.facade.statusFilter()) {
      case 'pending':
        return 'Nenhuma análise pendente na fila';
      case 'reviewed':
        return 'Nenhuma análise revisada ainda';
      default:
        return 'Nenhuma análise publicada disponível';
    }
  });

  protected readonly emptyDescription = computed(() => {
    switch (this.facade.statusFilter()) {
      case 'pending':
        return 'Todas as análises publicadas já possuem revisão humana registrada ou nenhum relato foi analisado ainda.';
      case 'reviewed':
        return 'Registre a primeira revisão humana a partir da aba de pendentes ou consulte incidentes importados.';
      default:
        return 'Importe um relato ASRS e execute um job de análise para iniciar o fluxo de revisão humana.';
    }
  });

  ngOnInit(): void {
    this.route.queryParamMap
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((params) => {
        this.facade.loadQueue(params.get('analysis'));
      });
  }

  protected onSubmitReview(payload: CreateHumanReviewRequest): void {
    this.facade.submitReview(payload);
  }

  protected isSelected(item: ReviewQueueItem): boolean {
    return item.analysis_version === this.facade.selectedAnalysisVersion();
  }

  protected queuePriorityLabel(status: PublishedAnalysisStatus): string {
    return status === 'review_required' ? 'Revisão obrigatória' : 'Concluída';
  }

  protected dispositionLabel(disposition: ProposalDisposition): string {
    switch (disposition) {
      case 'determined':
        return 'Determinada';
      case 'ambiguous':
        return 'Ambígua';
      case 'insufficient_evidence':
        return 'Evidência insuficiente';
    }
  }

  protected queueCardClasses(item: ReviewQueueItem): string {
    const selected = this.isSelected(item);
    const base =
      'w-full rounded-2xl border p-4 text-left transition focus:outline-none focus:ring-2 focus:ring-brand-500/40';
    return selected
      ? `${base} border-brand-500 bg-white shadow-sm ring-2 ring-brand-500/20`
      : `${base} border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/70`;
  }

  protected evidenceChipClasses(quote: string): string {
    const active = this.facade.activeQuote() === quote;
    const base =
      'max-w-full rounded-lg border px-2.5 py-1.5 text-left font-mono text-xs leading-snug transition break-words focus:outline-none focus:ring-2 focus:ring-amber-500/50';
    return active
      ? `${base} border-amber-500 bg-amber-200/80 font-semibold text-slate-950 ring-2 ring-amber-400/70`
      : `${base} border-amber-200 bg-amber-50 text-amber-950 hover:border-amber-400 hover:bg-amber-100`;
  }
}
