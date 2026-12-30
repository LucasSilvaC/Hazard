import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  computed,
  inject,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import { OVERVIEW_WINDOW_OPTIONS } from '../../core/contracts';
import {
  BadgeTone,
  EChartsCoreOption,
  EChartsPanel,
  EmptyState,
  ErrorBanner,
  MetricTile,
  PageHeader,
  formatDateTime,
  formatInteger,
  formatPercent,
} from '../../shared/ui';
import {
  buildDailySeriesChartOption,
  buildReviewDecisionsChartOption,
  buildTaxonomyChartOption,
} from './overview-charts';
import { OverviewFacade } from './overview.facade';

@Component({
  selector: 'hz-overview-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  providers: [OverviewFacade],
  imports: [
    RouterLink,
    PageHeader,
    MetricTile,
    EChartsPanel,
    EmptyState,
    ErrorBanner,
  ],
  template: `
    <hz-page-header
      eyebrow="Operação · Tendências"
      title="Visão geral operacional"
      subtitle="Indicadores consolidados de incidentes importados, taxonomia e decisões de revisão humana. Use Atualizar para consultar novos registros."
    >
      <div actions class="flex flex-wrap items-center gap-2">
        <div
          role="group"
          aria-label="Selecionar janela temporal"
          class="inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-xs"
        >
          @for (days of windowOptions; track days) {
            <button
              type="button"
              (click)="facade.setWindowDays(days)"
              [attr.aria-pressed]="facade.windowDays() === days"
              [class]="
                facade.windowDays() === days
                  ? 'rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white transition'
                  : 'rounded-lg px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900'
              "
            >
              {{ days }}d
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

    <div class="space-y-6">
      @if (facade.error(); as errorMessage) {
        <hz-error-banner
          title="Falha ao carregar visão geral operacional"
          [message]="errorMessage"
          [showRetry]="true"
          (retry)="facade.refresh()"
        />
      }

      @if (facade.loading() && facade.data() === null) {
        <div
          class="space-y-6"
          aria-busy="true"
          aria-label="Carregando visão geral operacional"
        >
          <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            @for (slot of skeletonKpiSlots; track slot) {
              <div class="animate-pulse rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
                <div class="h-3 w-32 rounded bg-slate-200"></div>
                <div class="mt-3 h-7 w-20 rounded bg-slate-200"></div>
                <div class="mt-2.5 h-3 w-44 rounded bg-slate-100"></div>
              </div>
            }
          </div>

          <div class="animate-pulse rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
            <div class="h-4 w-52 rounded bg-slate-200"></div>
            <div class="mt-2 h-3 w-80 rounded bg-slate-100"></div>
            <div class="mt-5 h-72 w-full rounded-xl bg-slate-100"></div>
          </div>

          <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
            @for (slot of skeletonChartSlots; track slot) {
              <div class="animate-pulse rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <div class="h-4 w-48 rounded bg-slate-200"></div>
                <div class="mt-2 h-3 w-72 rounded bg-slate-100"></div>
                <div class="mt-5 h-64 w-full rounded-xl bg-slate-100"></div>
              </div>
            }
          </div>
        </div>
      } @else if (facade.isEmpty()) {
        <hz-empty-state
          title="Nenhum dado operacional registrado ainda"
          description="Importe o primeiro relato ASRS e execute uma análise para acompanhar indicadores consolidados, tendências diárias, distribuição de taxonomia e revisões humanas."
        >
          <a
            routerLink="/incidents"
            class="inline-flex items-center justify-center rounded-xl bg-brand-600 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-brand-700"
          >
            Importar primeiro relato
          </a>
        </hz-empty-state>
      } @else if (facade.data(); as overview) {
        <div class="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
          <div class="flex flex-wrap items-center gap-2">
            <span class="rounded-full bg-slate-100 px-2.5 py-0.5 font-semibold text-slate-700 ring-1 ring-inset ring-slate-200">
              Totais de todo o histórico
            </span>
            <span>Série diária: últimos {{ overview.window_days }} dias (UTC)</span>
            @if (facade.lastLoadedAt(); as loadedAt) {
              <span>Atualizado em {{ formatTimestamp(loadedAt) }}</span>
            }
          </div>
          @if (facade.loading()) {
            <span class="inline-flex items-center gap-1.5 font-medium text-brand-700">
              <span class="h-2 w-2 animate-pulse rounded-full bg-brand-600" aria-hidden="true"></span>
              Sincronizando...
            </span>
          }
        </div>

        <section
          aria-label="Indicadores principais da operação"
          class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4"
        >
          <hz-metric-tile
            label="Incidentes importados"
            [value]="formatCount(overview.totals.total_reports)"
            [hint]="reportsHint()"
            tone="neutral"
          />
          <hz-metric-tile
            label="Taxa de revisão necessária"
            [value]="reviewRequiredRateDisplay()"
            [hint]="reviewRequiredHint()"
            [tone]="reviewRequiredTone()"
          />
          <hz-metric-tile
            label="Pendências na fila"
            [value]="formatCount(overview.totals.pending_review_count)"
            [hint]="pendingReviewHint()"
            [tone]="pendingReviewTone()"
          />
          <hz-metric-tile
            label="Revisões registradas"
            [value]="formatCount(facade.totalHumanReviews())"
            [hint]="humanReviewsHint()"
            tone="accent"
          />
        </section>

        <section
          aria-label="Evolução diária operacional"
          class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
        >
          <div class="mb-4 flex flex-wrap items-start justify-between gap-2">
            <div>
              <h2 class="text-base font-semibold text-slate-950">
                Evolução diária ({{ overview.window_days }} dias)
              </h2>
              <p class="mt-0.5 text-xs text-slate-500">
                Análises concluídas, encaminhamentos para revisão necessária, revisões humanas registradas e jobs criados por dia em UTC.
              </p>
            </div>
            <span class="rounded-md bg-slate-100 px-2 py-1 font-mono text-[11px] font-medium text-slate-600">
              {{ formatCount(overview.totals.completed_analyses) }} concluídas ·
              {{ formatCount(overview.totals.review_required_analyses) }} revisão obrigatória
            </span>
          </div>

          <hz-echarts-panel
            [option]="dailySeriesOption()"
            [empty]="!facade.hasDailyActivity()"
            heightClass="h-80"
            ariaLabel="Gráfico de evolução diária de análises, revisões humanas e jobs"
            emptyMessage="Nenhuma atividade operacional registrada na janela selecionada."
          />
        </section>

        <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <section
            aria-label="Distribuição de taxonomia"
            class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
          >
            <div class="mb-4">
              <h2 class="text-base font-semibold text-slate-950">
                Taxonomia: motor × correção humana
              </h2>
              <p class="mt-0.5 text-xs text-slate-500">
                Comparação entre classificações propostas pelo motor e correções humanas registradas nas 7 classes oficiais.
              </p>
            </div>

            <hz-echarts-panel
              [option]="taxonomyOption()"
              [empty]="!facade.hasTaxonomyActivity()"
              heightClass="h-80"
              ariaLabel="Gráfico comparativo de taxonomia entre proposta do motor e correção humana"
              emptyMessage="Nenhuma classificação ou correção de taxonomia registrada até o momento."
            />
          </section>

          <section
            aria-label="Decisões de revisão humana"
            class="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
          >
            <div>
              <div class="mb-4 flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h2 class="text-base font-semibold text-slate-950">
                    Decisões de revisão humana
                  </h2>
                  <p class="mt-0.5 text-xs text-slate-500">
                    Proporção das decisões imutáveis registradas na fila de auditoria.
                  </p>
                </div>
                <a
                  routerLink="/review-queue"
                  class="inline-flex shrink-0 items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-xs transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
                >
                  Abrir fila de revisão
                </a>
              </div>

              <hz-echarts-panel
                [option]="reviewDecisionsOption()"
                [empty]="!facade.hasReviewDecisions()"
                heightClass="h-64"
                ariaLabel="Gráfico de distribuição das decisões de revisão humana"
                emptyMessage="Nenhuma decisão de revisão humana registrada até o momento."
              />
            </div>

            <dl class="mt-4 grid grid-cols-3 gap-3 border-t border-slate-100 pt-4">
              <div class="rounded-xl border border-emerald-200/80 bg-emerald-50/60 px-3 py-2.5">
                <dt class="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-emerald-800">
                  <span class="h-2 w-2 rounded-full bg-emerald-500" aria-hidden="true"></span>
                  Aprovadas
                </dt>
                <dd class="mt-1 text-lg font-bold text-emerald-950 tabular-nums">
                  {{ formatCount(overview.review_decisions.approved) }}
                </dd>
              </div>

              <div class="rounded-xl border border-sky-200/80 bg-sky-50/60 px-3 py-2.5">
                <dt class="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-sky-800">
                  <span class="h-2 w-2 rounded-full bg-sky-600" aria-hidden="true"></span>
                  Corrigidas
                </dt>
                <dd class="mt-1 text-lg font-bold text-sky-950 tabular-nums">
                  {{ formatCount(overview.review_decisions.corrected) }}
                </dd>
              </div>

              <div class="rounded-xl border border-rose-200/80 bg-rose-50/60 px-3 py-2.5">
                <dt class="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-rose-800">
                  <span class="h-2 w-2 rounded-full bg-rose-600" aria-hidden="true"></span>
                  Rejeitadas
                </dt>
                <dd class="mt-1 text-lg font-bold text-rose-950 tabular-nums">
                  {{ formatCount(overview.review_decisions.rejected) }}
                </dd>
              </div>
            </dl>
          </section>
        </div>
      }
    </div>
  `,
})
export class OverviewPage implements OnInit {
  protected readonly facade = inject(OverviewFacade);

  protected readonly windowOptions = OVERVIEW_WINDOW_OPTIONS;
  protected readonly skeletonKpiSlots = [1, 2, 3, 4];
  protected readonly skeletonChartSlots = [1, 2];

  protected readonly formatCount = formatInteger;
  protected readonly formatTimestamp = formatDateTime;

  protected readonly reviewRequiredRateDisplay = computed<string>(() => {
    const rate = this.facade.reviewRequiredRate();
    return rate === null ? '—' : formatPercent(rate);
  });

  protected readonly reviewRequiredTone = computed<BadgeTone>(() => {
    const rate = this.facade.reviewRequiredRate();
    return rate !== null && rate > 0 ? 'warning' : 'neutral';
  });

  protected readonly pendingReviewTone = computed<BadgeTone>(() => {
    const pending = this.facade.data()?.totals.pending_review_count ?? 0;
    return pending > 0 ? 'warning' : 'success';
  });

  protected readonly reportsHint = computed<string>(() => {
    const totals = this.facade.data()?.totals;
    if (totals === undefined) {
      return '';
    }
    return `${formatInteger(totals.total_narratives)} narrativas · ${formatInteger(totals.active_jobs_count)} jobs ativos · ${formatInteger(totals.failed_jobs_count)} falhos`;
  });

  protected readonly reviewRequiredHint = computed<string>(() => {
    const totals = this.facade.data()?.totals;
    if (totals === undefined) {
      return '';
    }
    return `${formatInteger(totals.review_required_analyses)} de ${formatInteger(totals.total_analyses)} análises publicadas`;
  });

  protected readonly pendingReviewHint = computed<string>(() => {
    const totals = this.facade.data()?.totals;
    if (totals === undefined) {
      return '';
    }
    return `${formatInteger(totals.reviewed_analyses_count)} análises revisadas`;
  });

  protected readonly humanReviewsHint = computed<string>(() => {
    const decisions = this.facade.data()?.review_decisions;
    if (decisions === undefined) {
      return '';
    }
    return `${formatInteger(decisions.approved)} aprov. · ${formatInteger(decisions.corrected)} corr. · ${formatInteger(decisions.rejected)} rej.`;
  });

  protected readonly dailySeriesOption = computed<EChartsCoreOption>(() =>
    buildDailySeriesChartOption(this.facade.data()?.daily_series ?? []),
  );

  protected readonly taxonomyOption = computed<EChartsCoreOption>(() =>
    buildTaxonomyChartOption(this.facade.data()?.taxonomy_distribution ?? []),
  );

  protected readonly reviewDecisionsOption = computed<EChartsCoreOption>(() =>
    buildReviewDecisionsChartOption(
      this.facade.data()?.review_decisions ?? {
        approved: 0,
        corrected: 0,
        rejected: 0,
      },
    ),
  );

  ngOnInit(): void {
    this.facade.load();
  }
}
