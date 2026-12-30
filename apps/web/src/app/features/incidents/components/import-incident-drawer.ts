import {
  ChangeDetectionStrategy,
  Component,
  computed,
  effect,
  input,
  output,
  signal,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import { computeUtf8Sha256 } from '../../../core/api';
import { AnalysisProfile, Job } from '../../../core/contracts';
import {
  ErrorBanner,
  StatusBadge,
  jobStateLabel,
  jobStateTone,
  shortId,
} from '../../../shared/ui';
import { ImportAndScheduleInput } from '../incidents.facade';

const SYNTHETIC_EXAMPLE = {
  acn: '900101',
  sourceRevision: 'asrs.synthetic.2026',
  reportId: 'synthetic-maintenance-1',
  groupId: 'synthetic-group-1',
  narrativeVersion: 'synthetic.v1',
  narrative:
    'The mechanic reported fatigue after a double shift. The panel fasteners were left loose.',
} as const;

@Component({
  selector: 'hz-import-incident-drawer',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, ErrorBanner, StatusBadge],
  host: {
    '(document:keydown.escape)': 'handleEscape()',
  },
  template: `
    @if (open()) {
      <div
        class="fixed inset-0 z-50 flex justify-end bg-slate-950/55 backdrop-blur-[2px]"
        role="presentation"
        (click)="handleBackdropClick($event)"
      >
        <section
          role="dialog"
          aria-modal="true"
          aria-labelledby="import-drawer-title"
          class="flex h-full w-full max-w-2xl flex-col bg-white shadow-2xl ring-1 ring-slate-200"
        >
          <header class="flex items-start justify-between gap-4 border-b border-slate-200 px-6 py-5">
            <div class="space-y-1">
              <p class="text-xs font-semibold uppercase tracking-widest text-brand-700">
                Ingestão ASRS
              </p>
              <h2
                id="import-drawer-title"
                class="text-lg font-bold tracking-tight text-slate-950"
              >
                Importar relato e agendar análise
              </h2>
              <p class="text-xs leading-relaxed text-slate-600">
                O hash SHA-256 é calculado automaticamente sobre os bytes UTF-8 exatos da narrativa antes do envio para a API.
              </p>
            </div>
            <button
              type="button"
              (click)="requestClose()"
              aria-label="Fechar painel de importação"
              class="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-500 transition hover:bg-slate-100 hover:text-slate-900"
            >
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 18 18 6M6 6l12 12" />
              </svg>
            </button>
          </header>

          <div class="flex-1 space-y-5 overflow-y-auto px-6 py-5">
            <div class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-brand-200/80 bg-brand-50/60 px-4 py-3">
              <div class="min-w-0">
                <p class="text-xs font-semibold text-brand-700">
                  Teste rápido do fluxo completo
                </p>
                <p class="text-xs text-slate-600">
                  Preencha com um relato sintético de manutenção para validar ingestão, SHA-256 e execução do worker.
                </p>
              </div>
              <button
                type="button"
                (click)="fillSyntheticExample()"
                class="inline-flex shrink-0 items-center justify-center rounded-lg border border-brand-200 bg-white px-3 py-1.5 text-xs font-semibold text-brand-700 shadow-xs transition hover:bg-brand-100/70"
              >
                Preencher exemplo sintético
              </button>
            </div>

            @if (importError()) {
              <hz-error-banner
                title="Falha na importação ou agendamento"
                [message]="importError() ?? ''"
              />
            }

            @if (importedReportId() || activeJob()) {
              <section class="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3">
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <div class="flex items-center gap-2">
                    <span class="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Acompanhamento do envio
                    </span>
                    @if (activeJob(); as job) {
                      <hz-status-badge
                        [label]="formatJobState(job.state)"
                        [tone]="resolveJobTone(job.state)"
                        [dot]="true"
                      />
                    } @else {
                      <hz-status-badge label="Relato importado" tone="success" [dot]="true" />
                    }
                  </div>
                  @if (polling()) {
                    <span class="inline-flex items-center gap-1.5 text-xs font-medium text-brand-700">
                      <span class="h-2 w-2 animate-pulse rounded-full bg-brand-600" aria-hidden="true"></span>
                      Atualizando status do job...
                    </span>
                  }
                </div>

                @if (activeJob(); as job) {
                  <dl class="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
                    <div>
                      <dt class="text-slate-500">Job</dt>
                      <dd class="mt-0.5 font-mono font-semibold text-slate-900">
                        {{ formatShortId(job.job_id) }}
                      </dd>
                    </div>
                    <div>
                      <dt class="text-slate-500">Perfil</dt>
                      <dd class="mt-0.5 font-mono font-medium text-slate-900">
                        {{ job.profile_id }}
                      </dd>
                    </div>
                    <div>
                      <dt class="text-slate-500">Tentativas</dt>
                      <dd class="mt-0.5 font-mono font-semibold tabular-nums text-slate-900">
                        {{ job.attempt_count }}/{{ job.max_attempts }}
                      </dd>
                    </div>
                    <div>
                      <dt class="text-slate-500">Análise</dt>
                      <dd class="mt-0.5 font-mono font-medium text-slate-900">
                        {{ formatShortId(job.analysis_version) }}
                      </dd>
                    </div>
                  </dl>
                  @if (job.last_error) {
                    <p class="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 font-mono text-xs text-rose-900 break-words">
                      {{ job.last_error }}
                    </p>
                  }
                } @else {
                  <p class="text-xs text-slate-600">
                    Relato armazenado sem agendamento imediato de análise.
                  </p>
                }

                @if (importedReportId(); as reportId) {
                  <div class="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pt-3">
                    <span class="font-mono text-xs text-slate-600">
                      report_id: {{ reportId }}
                    </span>
                    <a
                      [routerLink]="['/incidents', reportId]"
                      (click)="requestClose()"
                      class="inline-flex items-center gap-1.5 rounded-lg bg-cockpit-900 px-3.5 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-cockpit-800"
                    >
                      Inspecionar incidente
                      <svg class="h-3.5 w-3.5" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
                        <path fill-rule="evenodd" d="M3 10a.75.75 0 0 1 .75-.75h10.638L10.23 5.29a.75.75 0 1 1 1.04-1.08l5.5 5.25a.75.75 0 0 1 0 1.08l-5.5 5.25a.75.75 0 1 1-1.04-1.08l4.158-3.96H3.75A.75.75 0 0 1 3 10Z" clip-rule="evenodd" />
                      </svg>
                    </a>
                  </div>
                }
              </section>
            }

            <form class="space-y-4" (submit)="handleSubmit($event)">
              <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <label class="block space-y-1.5">
                  <span class="text-xs font-semibold text-slate-700">
                    ACN (ASRS) *
                  </span>
                  <input
                    type="text"
                    required
                    [value]="acn()"
                    (input)="acn.set(readInputValue($event))"
                    placeholder="Ex.: 900101"
                    class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                  />
                </label>

                <label class="block space-y-1.5">
                  <span class="text-xs font-semibold text-slate-700">
                    Revisão da fonte (source_revision) *
                  </span>
                  <input
                    type="text"
                    required
                    [value]="sourceRevision()"
                    (input)="sourceRevision.set(readInputValue($event))"
                    placeholder="Ex.: asrs.2026.01"
                    class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                  />
                </label>

                <label class="block space-y-1.5">
                  <span class="text-xs font-semibold text-slate-700">
                    Identificador do relato (report_id) *
                  </span>
                  <input
                    type="text"
                    required
                    [value]="reportId()"
                    (input)="reportId.set(readInputValue($event))"
                    placeholder="Ex.: asrs-900101"
                    class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                  />
                </label>

                <label class="block space-y-1.5">
                  <span class="text-xs font-semibold text-slate-700">
                    Grupo do relato (group_id) *
                  </span>
                  <input
                    type="text"
                    required
                    [value]="groupId()"
                    (input)="groupId.set(readInputValue($event))"
                    placeholder="Ex.: maintenance-sample"
                    class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                  />
                </label>

                <label class="block space-y-1.5">
                  <span class="text-xs font-semibold text-slate-700">
                    Versão da narrativa *
                  </span>
                  <input
                    type="text"
                    required
                    [value]="narrativeVersion()"
                    (input)="narrativeVersion.set(readInputValue($event))"
                    placeholder="Ex.: v1"
                    class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                  />
                </label>

                <label class="block space-y-1.5">
                  <span class="text-xs font-semibold text-slate-700">
                    Perfil de análise (opcional)
                  </span>
                  <select
                    [value]="profileId()"
                    (change)="handleProfileChange($event)"
                    [disabled]="profilesLoading()"
                    class="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20 disabled:bg-slate-100"
                  >
                    <option value="">Somente importar (não agendar)</option>
                    @for (profile of profiles(); track profile.profile_id) {
                      <option [value]="profile.profile_id">
                        {{ profile.profile_id }} (máx. {{ profile.max_attempts }} tent.)
                      </option>
                    }
                  </select>
                </label>
              </div>

              <label class="block space-y-1.5">
                <span class="flex items-center justify-between text-xs font-semibold text-slate-700">
                  <span>Narrativa original do relato *</span>
                  <span class="font-mono font-normal text-slate-500">
                    {{ narrativeByteLength() }} bytes UTF-8
                  </span>
                </span>
                <textarea
                  rows="7"
                  required
                  [value]="narrative()"
                  (input)="narrative.set(readTextareaValue($event))"
                  placeholder="Cole ou digite a narrativa integral exatamente como reportada na fonte ASRS..."
                  class="w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 font-mono text-sm leading-relaxed text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                ></textarea>
              </label>

              <div class="rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5">
                <div class="flex items-center justify-between gap-2">
                  <span class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Prévia SHA-256 (UTF-8 exato)
                  </span>
                  @if (hashing()) {
                    <span class="text-[11px] text-slate-500">Calculando...</span>
                  }
                </div>
                <p class="mt-1 break-all font-mono text-xs text-slate-800">
                  {{ narrativeSha256() || 'Digite a narrativa para calcular o digest criptográfico.' }}
                </p>
              </div>

              <div class="flex flex-wrap items-center justify-end gap-2 border-t border-slate-200 pt-4">
                <button
                  type="button"
                  (click)="clearForm()"
                  [disabled]="importing()"
                  class="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50 disabled:opacity-50"
                >
                  Limpar formulário
                </button>
                <button
                  type="button"
                  (click)="requestClose()"
                  class="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
                >
                  Fechar
                </button>
                <button
                  type="submit"
                  [disabled]="!canSubmit()"
                  class="inline-flex items-center justify-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  @if (importing()) {
                    <span>Enviando...</span>
                  } @else if (profileId()) {
                    <span>Importar e agendar análise</span>
                  } @else {
                    <span>Importar relato</span>
                  }
                </button>
              </div>
            </form>
          </div>
        </section>
      </div>
    }
  `,
})
export class ImportIncidentDrawer {
  readonly open = input.required<boolean>();
  readonly profiles = input<readonly AnalysisProfile[]>([]);
  readonly profilesLoading = input<boolean>(false);
  readonly importing = input<boolean>(false);
  readonly polling = input<boolean>(false);
  readonly importError = input<string | null>(null);
  readonly activeJob = input<Job | null>(null);
  readonly importedReportId = input<string | null>(null);

  readonly closeDrawer = output<void>();
  readonly submitImport = output<ImportAndScheduleInput>();
  readonly resetRequested = output<void>();

  protected readonly acn = signal('');
  protected readonly sourceRevision = signal('asrs.2026.01');
  protected readonly reportId = signal('');
  protected readonly groupId = signal('maintenance-sample');
  protected readonly narrativeVersion = signal('v1');
  protected readonly narrative = signal('');
  protected readonly profileId = signal('');
  protected readonly profileTouched = signal(false);

  protected readonly narrativeSha256 = signal('');
  protected readonly hashing = signal(false);

  private hashGeneration = 0;

  protected readonly narrativeByteLength = computed(
    () => new TextEncoder().encode(this.narrative()).length,
  );

  protected readonly canSubmit = computed(() => {
    if (this.importing()) {
      return false;
    }
    return (
      this.acn().trim().length > 0 &&
      this.sourceRevision().trim().length > 0 &&
      this.reportId().trim().length > 0 &&
      this.groupId().trim().length > 0 &&
      this.narrativeVersion().trim().length > 0 &&
      this.narrative().trim().length > 0
    );
  });

  constructor() {
    effect(() => {
      const available = this.profiles();
      if (!this.profileTouched() && this.profileId() === '' && available.length > 0) {
        const preferred =
          available.find((item) => item.profile_id === 'deterministic.v1') ??
          available[0];
        if (preferred !== undefined) {
          this.profileId.set(preferred.profile_id);
        }
      }
    });

    effect(() => {
      const text = this.narrative();
      const generation = ++this.hashGeneration;
      if (text.length === 0) {
        this.narrativeSha256.set('');
        this.hashing.set(false);
        return;
      }
      this.hashing.set(true);
      void computeUtf8Sha256(text).then((digest) => {
        if (generation === this.hashGeneration) {
          this.narrativeSha256.set(digest);
          this.hashing.set(false);
        }
      });
    });
  }

  protected handleEscape(): void {
    if (this.open()) {
      this.requestClose();
    }
  }

  protected handleBackdropClick(event: MouseEvent): void {
    if (event.target === event.currentTarget) {
      this.requestClose();
    }
  }

  protected requestClose(): void {
    this.closeDrawer.emit();
  }

  protected fillSyntheticExample(): void {
    this.acn.set(SYNTHETIC_EXAMPLE.acn);
    this.sourceRevision.set(SYNTHETIC_EXAMPLE.sourceRevision);
    this.reportId.set(SYNTHETIC_EXAMPLE.reportId);
    this.groupId.set(SYNTHETIC_EXAMPLE.groupId);
    this.narrativeVersion.set(SYNTHETIC_EXAMPLE.narrativeVersion);
    this.narrative.set(SYNTHETIC_EXAMPLE.narrative);
  }

  protected clearForm(): void {
    this.acn.set('');
    this.sourceRevision.set('asrs.2026.01');
    this.reportId.set('');
    this.groupId.set('maintenance-sample');
    this.narrativeVersion.set('v1');
    this.narrative.set('');
    this.resetRequested.emit();
  }

  protected handleProfileChange(event: Event): void {
    this.profileTouched.set(true);
    this.profileId.set(this.readSelectValue(event));
  }

  protected handleSubmit(event: Event): void {
    event.preventDefault();
    if (!this.canSubmit()) {
      return;
    }

    const selectedProfile = this.profileId().trim();
    this.submitImport.emit({
      acn: this.acn().trim(),
      sourceRevision: this.sourceRevision().trim(),
      reportId: this.reportId().trim(),
      groupId: this.groupId().trim(),
      narrativeVersion: this.narrativeVersion().trim(),
      narrative: this.narrative(),
      profileId: selectedProfile.length > 0 ? selectedProfile : null,
    });
  }

  protected readInputValue(event: Event): string {
    const target = event.target;
    return target instanceof HTMLInputElement ? target.value : '';
  }

  protected readTextareaValue(event: Event): string {
    const target = event.target;
    return target instanceof HTMLTextAreaElement ? target.value : '';
  }

  protected readSelectValue(event: Event): string {
    const target = event.target;
    return target instanceof HTMLSelectElement ? target.value : '';
  }

  protected formatJobState = jobStateLabel;
  protected resolveJobTone = jobStateTone;
  protected formatShortId = shortId;
}
