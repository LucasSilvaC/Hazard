import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  inject,
  signal,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import {
  IncidentAnalysisStatusFilter,
  IncidentReviewStateFilter,
  JobState,
} from '../../core/contracts';
import {
  EmptyState,
  ErrorBanner,
  MetricTile,
  PageHeader,
  StatusBadge,
  analysisStatusLabel,
  analysisStatusTone,
  formatDateTime,
  jobStateLabel,
  jobStateTone,
  reviewDecisionLabel,
  reviewDecisionTone,
} from '../../shared/ui';
import { ImportIncidentDrawer } from './components/import-incident-drawer';
import { ImportAndScheduleInput, IncidentsFacade } from './incidents.facade';

function parseJobStateFilter(value: string): JobState | '' {
  if (
    value === 'queued' ||
    value === 'running' ||
    value === 'succeeded' ||
    value === 'failed'
  ) {
    return value;
  }
  return '';
}

function parseAnalysisStatusFilter(
  value: string,
): IncidentAnalysisStatusFilter | '' {
  if (
    value === 'completed' ||
    value === 'review_required' ||
    value === 'none'
  ) {
    return value;
  }
  return '';
}

function parseReviewStateFilter(value: string): IncidentReviewStateFilter {
  if (value === 'pending' || value === 'reviewed' || value === 'all') {
    return value;
  }
  return 'all';
}

@Component({
  selector: 'hz-incidents-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  providers: [IncidentsFacade],
  imports: [
    RouterLink,
    PageHeader,
    MetricTile,
    StatusBadge,
    EmptyState,
    ErrorBanner,
    ImportIncidentDrawer,
  ],
  template: `
    <hz-page-header
      eyebrow="Operação ASRS"
      title="Incidentes"
      subtitle="Consulte relatos importados, acompanhe jobs assíncronos de análise, inspecione evidências verificáveis e verifique o estado da revisão humana."
    >
      <div actions class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          (click)="refresh()"
          [disabled]="facade.loading()"
          class="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-xs transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0 3.181 3.183a8.25 8.25 0 0 0 13.803-3.7M4.031 9.865a8.25 8.25 0 0 1 13.803-3.7l3.181 3.182m0-4.991v4.99" />
          </svg>
          <span>Atualizar</span>
        </button>
        <button
          type="button"
          (click)="openImportDrawer()"
          class="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-brand-700"
        >
          <svg class="h-4 w-4" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
            <path d="M10.75 4.75a.75.75 0 0 0-1.5 0v4.5h-4.5a.75.75 0 0 0 0 1.5h4.5v4.5a.75.75 0 0 0 1.5 0v-4.5h4.5a.75.75 0 0 0 0-1.5h-4.5v-4.5Z" />
          </svg>
          <span>Importar relato ASRS</span>
        </button>
      </div>
    </hz-page-header>

    <section
      aria-label="Resumo operacional dos incidentes listados"
      class="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4"
    >
      <hz-metric-tile
        label="Total listados"
        [value]="facade.incidents().length"
        [hint]="'Total correspondente na API: ' + facade.total()"
        tone="neutral"
      />
      <hz-metric-tile
        label="Aguardando revisão"
        [value]="facade.awaitingReviewCount()"
        hint="Análises publicadas sem decisão humana"
        tone="warning"
      />
      <hz-metric-tile
        label="Concluídos"
        [value]="facade.completedCount()"
        hint="Última análise com status concluída"
        tone="success"
      />
      <hz-metric-tile
        label="Em fila / processamento"
        [value]="facade.inProgressCount()"
        hint="Jobs nos estados na fila ou em execução"
        tone="info"
      />
    </section>

    <section
      aria-label="Filtros de incidentes"
      class="mb-6 rounded-xl border border-slate-200 bg-white p-4 shadow-xs"
    >
      <form
        class="grid grid-cols-1 gap-3 md:grid-cols-12 md:items-end"
        (submit)="handleSearchSubmit($event)"
      >
        <label class="block space-y-1 md:col-span-4">
          <span class="text-xs font-semibold text-slate-600">
            Buscar por report_id ou ACN
          </span>
          <div class="flex gap-2">
            <input
              type="search"
              [value]="searchDraft()"
              (input)="searchDraft.set(readInputValue($event))"
              placeholder="Ex.: synthetic-maintenance-1 ou 900101"
              class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
            />
            <button
              type="submit"
              class="shrink-0 rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
            >
              Buscar
            </button>
          </div>
        </label>

        <label class="block space-y-1 md:col-span-2">
          <span class="text-xs font-semibold text-slate-600">Job</span>
          <select
            [value]="facade.filters().job_state"
            (change)="handleJobStateChange($event)"
            class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
          >
            <option value="">Todos</option>
            <option value="queued">Na fila</option>
            <option value="running">Em execução</option>
            <option value="succeeded">Concluído</option>
            <option value="failed">Falhou</option>
          </select>
        </label>

        <label class="block space-y-1 md:col-span-3">
          <span class="text-xs font-semibold text-slate-600">Análise</span>
          <select
            [value]="facade.filters().analysis_status"
            (change)="handleAnalysisStatusChange($event)"
            class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
          >
            <option value="">Todas</option>
            <option value="completed">Concluída</option>
            <option value="review_required">Revisão necessária</option>
            <option value="none">Sem análise</option>
          </select>
        </label>

        <label class="block space-y-1 md:col-span-2">
          <span class="text-xs font-semibold text-slate-600">Revisão humana</span>
          <select
            [value]="facade.filters().review_state"
            (change)="handleReviewStateChange($event)"
            class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
          >
            <option value="all">Todas</option>
            <option value="pending">Pendente</option>
            <option value="reviewed">Revisada</option>
          </select>
        </label>

        <div class="flex md:col-span-1 md:justify-end">
          <button
            type="button"
            (click)="clearFilters()"
            [disabled]="!facade.hasActiveFilters() && searchDraft().trim().length === 0"
            class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-45 md:w-auto"
          >
            Limpar
          </button>
        </div>
      </form>
    </section>

    @if (facade.error(); as errorMessage) {
      <div class="mb-6">
        <hz-error-banner
          title="Não foi possível carregar os incidentes"
          [message]="errorMessage"
          [showRetry]="true"
          (retry)="refresh()"
        />
      </div>
    }

    @if (facade.loading() && facade.incidents().length === 0) {
      <section
        aria-live="polite"
        class="rounded-xl border border-slate-200 bg-white p-8 shadow-xs"
      >
        <div class="space-y-3">
          <div class="h-4 w-48 animate-pulse rounded bg-slate-200"></div>
          <div class="h-10 w-full animate-pulse rounded-lg bg-slate-100"></div>
          <div class="h-10 w-full animate-pulse rounded-lg bg-slate-100"></div>
          <div class="h-10 w-full animate-pulse rounded-lg bg-slate-100"></div>
        </div>
      </section>
    } @else if (facade.incidents().length === 0) {
      @if (facade.hasActiveFilters()) {
        <hz-empty-state
          title="Nenhum incidente corresponde aos filtros"
          description="Ajuste ou limpe os filtros de busca, job, análise ou revisão humana para visualizar outros relatos cadastrados."
        >
          <button
            type="button"
            (click)="clearFilters()"
            class="rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 shadow-xs transition hover:bg-slate-50"
          >
            Limpar filtros
          </button>
        </hz-empty-state>
      } @else {
        <hz-empty-state
          title="Nenhum incidente registrado ainda"
          description="Importe o primeiro relato ASRS para armazenar a narrativa com hash SHA-256 verificável e agendar uma análise no motor do Hazard."
        >
          <button
            type="button"
            (click)="openImportDrawer()"
            class="rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-brand-700"
          >
            Importar relato ASRS
          </button>
        </hz-empty-state>
      }
    } @else {
      <section class="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <div class="flex items-center justify-between border-b border-slate-200 bg-slate-50/70 px-4 py-2.5 text-xs text-slate-600">
          <span>
            Exibindo <strong class="font-semibold text-slate-900">{{ facade.incidents().length }}</strong>
            de <strong class="font-semibold text-slate-900">{{ facade.total() }}</strong> incidentes
          </span>
          @if (facade.loading()) {
            <span class="inline-flex items-center gap-1.5 font-medium text-brand-700">
              <span class="h-2 w-2 animate-pulse rounded-full bg-brand-600" aria-hidden="true"></span>
              Sincronizando...
            </span>
          }
        </div>

        <div class="overflow-x-auto">
          <table class="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead class="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th scope="col" class="px-4 py-3">Incidente</th>
                <th scope="col" class="px-4 py-3">Versão narrativa</th>
                <th scope="col" class="px-4 py-3">Job</th>
                <th scope="col" class="px-4 py-3">Análise</th>
                <th scope="col" class="px-4 py-3">Revisão humana</th>
                <th scope="col" class="px-4 py-3">Atualizado em</th>
                <th scope="col" class="px-4 py-3 text-right">Ação</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 bg-white">
              @for (item of facade.incidents(); track item.report_id) {
                <tr class="transition hover:bg-slate-50/80">
                  <td class="px-4 py-3.5 align-top">
                    <div class="space-y-0.5">
                      <a
                        [routerLink]="['/incidents', item.report_id]"
                        class="font-mono text-sm font-semibold text-slate-950 hover:text-brand-700 hover:underline"
                      >
                        {{ item.report_id }}
                      </a>
                      <div class="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                        <span>ACN {{ item.acn }}</span>
                        <span aria-hidden="true">·</span>
                        <span>
                          {{ item.narrative_count }}
                          {{ item.narrative_count === 1 ? 'versão' : 'versões' }}
                        </span>
                      </div>
                    </div>
                  </td>

                  <td class="px-4 py-3.5 align-top">
                    <span class="inline-flex rounded-md bg-slate-100 px-2 py-0.5 font-mono text-xs font-medium text-slate-700">
                      {{ item.latest_narrative_version }}
                    </span>
                  </td>

                  <td class="px-4 py-3.5 align-top">
                    <div class="space-y-1">
                      <hz-status-badge
                        [label]="formatJobState(item.latest_job_state)"
                        [tone]="resolveJobTone(item.latest_job_state)"
                        [dot]="item.latest_job_state !== null"
                      />
                      @if (item.latest_profile_id) {
                        <p class="font-mono text-[11px] text-slate-500">
                          {{ item.latest_profile_id }}
                        </p>
                      }
                    </div>
                  </td>

                  <td class="px-4 py-3.5 align-top">
                    <div class="space-y-1">
                      <hz-status-badge
                        [label]="formatAnalysisStatus(item.latest_analysis_status)"
                        [tone]="resolveAnalysisTone(item.latest_analysis_status)"
                        [dot]="item.latest_analysis_status !== null"
                      />
                      @if (item.latest_classification_label) {
                        <p class="text-xs font-medium text-slate-700">
                          {{ item.latest_classification_label }}
                        </p>
                      }
                    </div>
                  </td>

                  <td class="px-4 py-3.5 align-top">
                    <div class="space-y-1">
                      <hz-status-badge
                        [label]="formatReviewDecision(item.latest_review_decision)"
                        [tone]="resolveReviewTone(item.latest_review_decision)"
                        [dot]="item.latest_review_decision !== null"
                      />
                      <p class="text-xs text-slate-500">
                        {{ item.review_count }}
                        {{ item.review_count === 1 ? 'revisão' : 'revisões' }}
                      </p>
                    </div>
                  </td>

                  <td class="whitespace-nowrap px-4 py-3.5 align-top text-xs text-slate-600 tabular-nums">
                    {{ formatUpdatedAt(item.updated_at) }}
                  </td>

                  <td class="whitespace-nowrap px-4 py-3.5 align-top text-right">
                    <a
                      [routerLink]="['/incidents', item.report_id]"
                      class="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 shadow-xs transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
                    >
                      Inspecionar
                    </a>
                  </td>
                </tr>
              }
            </tbody>
          </table>
        </div>
      </section>
    }

    <hz-import-incident-drawer
      [open]="importDrawerOpen()"
      [profiles]="facade.profiles()"
      [profilesLoading]="facade.profilesLoading()"
      [importing]="facade.importing()"
      [polling]="facade.polling()"
      [importError]="facade.importError()"
      [activeJob]="facade.activeJob()"
      [importedReportId]="facade.importedReportId()"
      (closeDrawer)="closeImportDrawer()"
      (submitImport)="handleImportSubmit($event)"
      (resetRequested)="facade.resetImportState()"
    />
  `,
})
export class IncidentsPage implements OnInit {
  protected readonly facade = inject(IncidentsFacade);
  protected readonly importDrawerOpen = signal(false);
  protected readonly searchDraft = signal('');

  ngOnInit(): void {
    this.facade.loadIncidents();
    this.facade.loadProfiles();
  }

  protected refresh(): void {
    this.facade.loadIncidents();
  }

  protected openImportDrawer(): void {
    if (this.facade.profiles().length === 0 && !this.facade.profilesLoading()) {
      this.facade.loadProfiles();
    }
    this.importDrawerOpen.set(true);
  }

  protected closeImportDrawer(): void {
    this.importDrawerOpen.set(false);
  }

  protected handleImportSubmit(payload: ImportAndScheduleInput): void {
    void this.facade.importAndSchedule(payload);
  }

  protected handleSearchSubmit(event: Event): void {
    event.preventDefault();
    this.facade.updateFilters({ q: this.searchDraft() });
  }

  protected handleJobStateChange(event: Event): void {
    this.facade.updateFilters({
      job_state: parseJobStateFilter(this.readSelectValue(event)),
    });
  }

  protected handleAnalysisStatusChange(event: Event): void {
    this.facade.updateFilters({
      analysis_status: parseAnalysisStatusFilter(this.readSelectValue(event)),
    });
  }

  protected handleReviewStateChange(event: Event): void {
    this.facade.updateFilters({
      review_state: parseReviewStateFilter(this.readSelectValue(event)),
    });
  }

  protected clearFilters(): void {
    this.searchDraft.set('');
    this.facade.resetFilters();
  }

  protected readInputValue(event: Event): string {
    const target = event.target;
    return target instanceof HTMLInputElement ? target.value : '';
  }

  protected readSelectValue(event: Event): string {
    const target = event.target;
    return target instanceof HTMLSelectElement ? target.value : '';
  }

  protected formatJobState = jobStateLabel;
  protected resolveJobTone = jobStateTone;
  protected formatAnalysisStatus = analysisStatusLabel;
  protected resolveAnalysisTone = analysisStatusTone;
  protected formatReviewDecision = reviewDecisionLabel;
  protected resolveReviewTone = reviewDecisionTone;
  protected formatUpdatedAt = formatDateTime;
}
