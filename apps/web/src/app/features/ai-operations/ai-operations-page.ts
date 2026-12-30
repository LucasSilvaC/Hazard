import { ChangeDetectionStrategy, Component, OnInit, computed, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import {
  EChartsPanel,
  EmptyState,
  ErrorBanner,
  MetricTile,
  PageHeader,
  formatCurrency,
  formatDateTime,
  formatInteger,
  formatPercent,
} from '../../shared/ui';
import { buildBudgetChart, buildReliabilityChart } from './ai-operations-charts';
import { AiOperationsFacade } from './ai-operations.facade';

@Component({
  selector: 'hz-ai-operations-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  providers: [AiOperationsFacade],
  imports: [RouterLink, PageHeader, MetricTile, EChartsPanel, EmptyState, ErrorBanner],
  template: `
    <hz-page-header
      eyebrow="Motor · FinOps"
      title="Operações de IA e FinOps"
      subtitle="Orçamentos, chamadas de inferência e confiabilidade da fila, a partir dos registros persistidos."
    >
      <div actions class="flex flex-wrap items-end gap-2">
        <label class="flex flex-col gap-1 text-xs font-semibold text-slate-600">
          Perfil de análise
          <select
            #profile
            [value]="facade.profileId()"
            (change)="facade.setProfile(profile.value)"
            class="max-w-64 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500/40"
          >
            <option value="">Todos os perfis</option>
            @for (profileId of facade.profiles(); track profileId) {
              <option [value]="profileId">{{ profileId }}</option>
            }
          </select>
        </label>
        <button
          type="button"
          (click)="facade.load()"
          [disabled]="facade.loading()"
          class="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-semibold text-slate-700 shadow-xs hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-brand-500/40 disabled:opacity-50"
        >
          Atualizar
        </button>
      </div>
    </hz-page-header>

    <div class="space-y-6" [attr.aria-busy]="facade.loading()">
      @if (facade.loading()) {
        <p
          role="status"
          class="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600"
        >
          Carregando telemetria operacional…
        </p>
      } @else if (facade.error(); as message) {
        <hz-error-banner
          title="Falha ao carregar operações de IA"
          [message]="message"
          [showRetry]="true"
          (retry)="facade.load()"
        />
      } @else if (facade.isEmpty()) {
        <hz-empty-state
          title="Nenhuma atividade do motor registrada"
          description="O perfil selecionado ainda não tem orçamento, chamadas, cache ou jobs registrados. Importe e agende um relato para acompanhar a operação."
        >
          <a
            routerLink="/incidents"
            class="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800"
            >Ir para incidentes</a
          >
        </hz-empty-state>
      } @else if (facade.data(); as operations) {
        @if (facade.overrunBudgets().length > 0) {
          <div
            role="alert"
            class="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
          >
            <p class="font-semibold">Excesso de custo registrado (overrun)</p>
            @for (budget of facade.overrunBudgets(); track budget.profile_id) {
              <p class="mt-1 break-all">
                {{ budget.profile_id }} · {{ money(budget.spent, budget.currency) }} de
                {{ money(budget.budget_limit, budget.currency) }}
              </p>
            }
          </div>
        }
        @if (operations.inference_summary.unknown_calls > 0) {
          <div
            role="alert"
            class="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-950"
          >
            <p class="font-semibold">
              Consumo indeterminado:
              {{ integer(operations.inference_summary.unknown_calls) }} chamada(s)
            </p>
            <p class="mt-1">
              As reservas dessas chamadas permanecem retidas até a conciliação do consumo.
            </p>
          </div>
        }
        @if (operations.inference_summary.currency === null && operations.budgets.length > 0) {
          <p
            role="status"
            class="rounded-xl border border-sky-200 bg-sky-50 p-4 text-sm text-sky-950"
          >
            Os perfis têm moedas diferentes. Consulte os valores por perfil ou filtre um perfil para
            obter os totais monetários.
          </p>
        }

        <section aria-label="Indicadores FinOps" class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <hz-metric-tile
            label="Gasto realizado"
            [value]="
              summaryMoney(
                operations.inference_summary.total_spent,
                operations.inference_summary.currency
              )
            "
            hint="Custo das chamadas liquidadas"
            tone="accent"
          />
          <hz-metric-tile
            label="Saldo retido"
            [value]="
              summaryMoney(
                operations.inference_summary.total_held,
                operations.inference_summary.currency
              )
            "
            hint="Chamadas em andamento ou indeterminadas"
            tone="warning"
          />
          <hz-metric-tile
            label="Orçamento restante"
            [value]="summaryMoney(facade.remaining(), operations.inference_summary.currency)"
            hint="Disponível após gasto e reservas"
            [tone]="facade.overrunBudgets().length > 0 ? 'danger' : 'success'"
          />
          <hz-metric-tile
            label="Custo por análise concluída"
            [value]="
              summaryMoney(
                operations.inference_summary.cost_per_completed_analysis,
                operations.inference_summary.currency
              )
            "
            hint="Gasto realizado / análises completed; não é aceite humano"
          />
        </section>

        <section class="grid gap-6 xl:grid-cols-2">
          <article class="min-w-0 rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <h2 class="text-sm font-semibold text-slate-900">Consumo de orçamento por perfil</h2>
            <p class="mt-1 mb-4 text-xs text-slate-500">
              Percentual do limite de cada perfil; valores absolutos na tabela abaixo. Limites
              iguais a zero ficam sem escala percentual.
            </p>
            <hz-echarts-panel
              [option]="budgetChart()"
              [empty]="!hasBudgetScale()"
              ariaLabel="Gasto, retenção e saldo disponível como percentual do orçamento por perfil"
            />
          </article>
          <article class="min-w-0 rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <h2 class="text-sm font-semibold text-slate-900">Confiabilidade da fila</h2>
            <p class="mt-1 mb-4 text-xs text-slate-500">
              Estados de jobs à esquerda · Desfechos de tentativas à direita
            </p>
            <hz-echarts-panel
              [option]="reliabilityChart()"
              [empty]="
                operations.job_reliability.total_jobs === 0 &&
                operations.job_reliability.total_attempts === 0
              "
              ariaLabel="Distribuição de estados dos jobs e desfechos das tentativas"
            />
            <p class="mt-3 text-xs text-slate-600">
              {{ integer(operations.job_reliability.retried_jobs) }} jobs com retentativa de
              {{ integer(operations.job_reliability.total_jobs) }} · Taxa de retentativa:
              {{ percent(operations.job_reliability.retry_rate) }}
            </p>
          </article>
        </section>

        <section class="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
          <h2 class="px-5 py-4 text-sm font-semibold text-slate-900">Orçamentos e limites</h2>
          <div class="overflow-x-auto">
            <table class="w-full text-left text-sm">
              <caption class="sr-only">
                Valores monetários e versões de orçamento por perfil
              </caption>
              <thead class="border-y border-slate-200 bg-slate-50 text-xs text-slate-500">
                <tr>
                  <th scope="col" class="px-5 py-3">Perfil / tabela de preços</th>
                  <th scope="col" class="px-4 py-3">Limite</th>
                  <th scope="col" class="px-4 py-3">Gasto</th>
                  <th scope="col" class="px-4 py-3">Retido</th>
                  <th scope="col" class="px-4 py-3">Disponível</th>
                  <th scope="col" class="px-4 py-3">Teto por chamada</th>
                  <th scope="col" class="px-4 py-3">Atualizado</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100 text-slate-700">
                @for (budget of operations.budgets; track budget.profile_id) {
                  <tr>
                    <th scope="row" class="max-w-64 break-all px-5 py-3 font-medium text-slate-900">
                      {{ budget.profile_id
                      }}<span class="mt-1 block text-xs font-normal text-slate-500">{{
                        budget.rate_card_version
                      }}</span>
                    </th>
                    <td class="whitespace-nowrap px-4 py-3 tabular-nums">
                      {{ money(budget.budget_limit, budget.currency) }}
                    </td>
                    <td class="whitespace-nowrap px-4 py-3 tabular-nums">
                      {{ money(budget.spent, budget.currency) }}
                    </td>
                    <td class="whitespace-nowrap px-4 py-3 tabular-nums">
                      {{ money(budget.held, budget.currency) }}
                    </td>
                    <td class="whitespace-nowrap px-4 py-3 tabular-nums">
                      {{ money(budget.remaining, budget.currency) }}
                    </td>
                    <td class="whitespace-nowrap px-4 py-3 tabular-nums">
                      {{ money(budget.per_call_cap, budget.currency) }}
                    </td>
                    <td class="whitespace-nowrap px-4 py-3 text-xs">
                      {{ dateTime(budget.updated_at) }}
                    </td>
                  </tr>
                } @empty {
                  <tr>
                    <td colspan="7" class="px-5 py-6 text-slate-500">
                      Nenhum orçamento registrado para este filtro.
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </section>

        <section class="grid gap-6 lg:grid-cols-2">
          <article class="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
            <h2 class="px-5 py-4 text-sm font-semibold text-slate-900">
              Códigos de erro mais frequentes
            </h2>
            <div class="overflow-x-auto">
              <table class="w-full text-left text-sm">
                <caption class="sr-only">
                  Último código de erro dos jobs
                </caption>
                <thead class="border-y border-slate-200 bg-slate-50 text-xs text-slate-500">
                  <tr>
                    <th scope="col" class="px-5 py-3">Código last_error</th>
                    <th scope="col" class="px-5 py-3">Jobs</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100 text-slate-700">
                  @for (error of operations.job_reliability.top_errors; track error.error_code) {
                    <tr>
                      <th
                        scope="row"
                        class="break-all px-5 py-3 text-left font-mono text-xs font-medium"
                      >
                        {{ error.error_code }}
                      </th>
                      <td class="px-5 py-3 tabular-nums">{{ integer(error.count) }}</td>
                    </tr>
                  } @empty {
                    <tr>
                      <td colspan="2" class="px-5 py-6 text-slate-500">
                        Nenhum código de erro registrado.
                      </td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          </article>
          <article class="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
            <h2 class="px-5 py-4 text-sm font-semibold text-slate-900">
              Chamadas e cache de inferência
            </h2>
            <table class="w-full text-left text-sm">
              <caption class="sr-only">
                Contagem de chamadas e entradas persistidas de cache
              </caption>
              <tbody class="divide-y divide-slate-100 text-slate-700">
                <tr>
                  <th scope="row" class="px-5 py-3 font-medium">Chamadas liquidadas (settled)</th>
                  <td class="px-5 py-3 tabular-nums">
                    {{ integer(operations.inference_summary.settled_calls) }}
                  </td>
                </tr>
                <tr>
                  <th scope="row" class="px-5 py-3 font-medium">Em andamento (in_flight)</th>
                  <td class="px-5 py-3 tabular-nums">
                    {{ integer(operations.inference_summary.in_flight_calls) }}
                  </td>
                </tr>
                <tr>
                  <th scope="row" class="px-5 py-3 font-medium">Consumo indeterminado (unknown)</th>
                  <td class="px-5 py-3 tabular-nums">
                    {{ integer(operations.inference_summary.unknown_calls) }}
                  </td>
                </tr>
                <tr>
                  <th scope="row" class="px-5 py-3 font-medium">Entradas em inference_cache</th>
                  <td class="px-5 py-3 tabular-nums">
                    {{ integer(operations.inference_summary.cache_entries) }}
                  </td>
                </tr>
                <tr>
                  <th scope="row" class="px-5 py-3 font-medium">Análises concluídas</th>
                  <td class="px-5 py-3 tabular-nums">
                    {{ integer(operations.inference_summary.completed_analyses) }}
                  </td>
                </tr>
              </tbody>
            </table>
            <p class="px-5 py-4 text-xs text-slate-500">
              Entradas de cache representam o inventário persistido. A taxa de acerto não é
              registrada por este contrato.
            </p>
          </article>
        </section>

        <section class="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
          <h2 class="px-5 py-4 text-sm font-semibold text-slate-900">
            Inventário de versões do motor
          </h2>
          <div class="overflow-x-auto">
            <table class="w-full text-left text-sm">
              <caption class="sr-only">
                Versões presentes nas análises publicadas
              </caption>
              <thead class="border-y border-slate-200 bg-slate-50 text-xs text-slate-500">
                <tr>
                  <th scope="col" class="px-5 py-3">Perfil</th>
                  <th scope="col" class="px-4 py-3">Grafo</th>
                  <th scope="col" class="px-4 py-3">Prompt</th>
                  <th scope="col" class="px-4 py-3">Concluídas</th>
                  <th scope="col" class="px-4 py-3">Revisão necessária</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100 text-slate-700">
                @for (
                  version of operations.engine_versions;
                  track versionKey(
                    version.profile_id,
                    version.graph_version,
                    version.prompt_version
                  )
                ) {
                  <tr>
                    <th scope="row" class="break-all px-5 py-3 text-left font-medium">
                      {{ version.profile_id }}
                    </th>
                    <td class="break-all px-4 py-3 font-mono text-xs">
                      {{ version.graph_version }}
                    </td>
                    <td class="break-all px-4 py-3 font-mono text-xs">
                      {{ version.prompt_version }}
                    </td>
                    <td class="px-4 py-3 tabular-nums">{{ integer(version.completed_count) }}</td>
                    <td class="px-4 py-3 tabular-nums">
                      {{ integer(version.review_required_count) }}
                    </td>
                  </tr>
                } @empty {
                  <tr>
                    <td colspan="5" class="px-5 py-6 text-slate-500">
                      Nenhuma versão publicada para este filtro.
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </section>
        <p class="text-right text-xs text-slate-500">
          Atualizado em {{ dateTime(facade.loadedAt()) }}
        </p>
      }
    </div>
  `,
})
export class AiOperationsPage implements OnInit {
  readonly facade = inject(AiOperationsFacade);
  protected readonly money = formatCurrency;
  protected readonly integer = formatInteger;
  protected readonly percent = formatPercent;
  protected readonly dateTime = formatDateTime;
  protected readonly budgetChart = computed(() =>
    buildBudgetChart(this.facade.data()?.budgets ?? []),
  );
  protected readonly hasBudgetScale = computed(
    () => this.facade.data()?.budgets.some((budget) => budget.budget_limit > 0) ?? false,
  );
  protected readonly reliabilityChart = computed(() => {
    const reliability = this.facade.data()?.job_reliability;
    return reliability === undefined ? {} : buildReliabilityChart(reliability);
  });

  ngOnInit(): void {
    this.facade.load();
  }

  protected summaryMoney(amount: number | null, currency: string | null): string {
    return currency === null ? 'Indisponível' : formatCurrency(amount, currency);
  }

  protected versionKey(profile: string, graph: string, prompt: string): string {
    return JSON.stringify([profile, graph, prompt]);
  }
}
