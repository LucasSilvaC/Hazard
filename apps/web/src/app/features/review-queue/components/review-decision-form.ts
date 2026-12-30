import {
  ChangeDetectionStrategy,
  Component,
  computed,
  effect,
  inject,
  input,
  output,
} from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import {
  AbstractControl,
  NonNullableFormBuilder,
  ReactiveFormsModule,
  ValidationErrors,
} from '@angular/forms';
import { startWith } from 'rxjs';
import {
  CreateHumanReviewRequest,
  ReviewDecision,
  TAXONOMY_LABELS,
  TaxonomyLabel,
  isTaxonomyLabel,
} from '../../../core/contracts';

interface DecisionOption {
  readonly value: ReviewDecision;
  readonly title: string;
  readonly description: string;
}

const DECISION_OPTIONS: readonly DecisionOption[] = [
  {
    value: 'approved',
    title: 'Aprovar análise',
    description: 'Confirma a análise original produzida pelo motor.',
  },
  {
    value: 'corrected',
    title: 'Corrigir categoria',
    description: 'Define a categoria operacional adequada para o relato.',
  },
  {
    value: 'rejected',
    title: 'Rejeitar análise',
    description: 'Registra que a saída do motor não deve ser adotada.',
  },
];

function nonBlankValidator(
  control: AbstractControl<string>,
): ValidationErrors | null {
  return control.value.trim().length > 0 ? null : { blank: true };
}

function taxonomyLabelValidator(
  control: AbstractControl<TaxonomyLabel | ''>,
): ValidationErrors | null {
  return isTaxonomyLabel(control.value) ? null : { requiredTaxonomy: true };
}

@Component({
  selector: 'hz-review-decision-form',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [ReactiveFormsModule],
  template: `
    <form [formGroup]="form" (ngSubmit)="onSubmit()" novalidate class="space-y-5">
      <div
        role="note"
        class="flex items-start gap-3 rounded-xl border border-brand-200 bg-brand-50/70 px-4 py-3 text-xs leading-relaxed text-brand-700"
      >
        <svg
          class="mt-0.5 h-4 w-4 shrink-0 text-brand-600"
          viewBox="0 0 20 20"
          fill="currentColor"
          aria-hidden="true"
        >
          <path
            fill-rule="evenodd"
            d="M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0Zm-7-4a1 1 0 1 1-2 0 1 1 0 0 1 2 0ZM9 9a.75.75 0 0 0 0 1.5h.253a.25.25 0 0 1 .244.304l-.459 2.066A1.75 1.75 0 0 0 10.747 15H11a.75.75 0 0 0 0-1.5h-.253a.25.25 0 0 1-.244-.304l.459-2.066A1.75 1.75 0 0 0 9.253 9H9Z"
            clip-rule="evenodd"
          />
        </svg>
        <p class="font-medium">
          A revisão humana cria um registro imutável vinculado a esta versão da análise; o resultado original do motor é preservado integralmente.
        </p>
      </div>

      <fieldset class="space-y-2.5" [disabled]="submitting() || disabled()">
        <legend class="text-xs font-semibold uppercase tracking-wider text-slate-600">
          Decisão do revisor
        </legend>
        <div
          role="radiogroup"
          aria-label="Decisão de revisão humana"
          class="grid grid-cols-1 gap-2.5 sm:grid-cols-3"
        >
          @for (option of decisionOptions; track option.value) {
            <button
              type="button"
              role="radio"
              [attr.aria-checked]="selectedDecision() === option.value"
              [attr.data-decision]="option.value"
              (click)="selectDecision(option.value)"
              [class]="decisionButtonClasses(option.value)"
            >
              <span class="flex items-center justify-between gap-2">
                <span class="text-sm font-semibold">{{ option.title }}</span>
                <span [class]="decisionIndicatorClasses(option.value)" aria-hidden="true"></span>
              </span>
              <span class="mt-1 block text-xs leading-snug text-slate-600">
                {{ option.description }}
              </span>
            </button>
          }
        </div>
      </fieldset>

      @if (selectedDecision() === 'corrected') {
        <div class="space-y-1.5">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <label
              for="hz-review-corrected-label"
              class="block text-xs font-semibold uppercase tracking-wider text-slate-700"
            >
              Categoria corrigida <span class="text-rose-600">*</span>
            </label>
            @if (currentClassification()) {
              <span class="text-xs text-slate-500">
                Categoria original do motor:
                <strong class="font-semibold text-slate-700">{{ currentClassification() }}</strong>
              </span>
            }
          </div>
          <select
            id="hz-review-corrected-label"
            formControlName="correctedLabel"
            class="block w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 shadow-xs transition focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-500/20 disabled:cursor-not-allowed disabled:bg-slate-100"
          >
            <option value="">Selecione a categoria da taxonomia...</option>
            @for (label of taxonomyLabels; track label) {
              <option [value]="label">{{ label }}</option>
            }
          </select>
          @if (
            form.controls.correctedLabel.invalid &&
            (form.controls.correctedLabel.touched || form.controls.correctedLabel.dirty)
          ) {
            <p class="text-xs font-medium text-rose-700">
              Selecione uma categoria válida da taxonomia para registrar uma correção.
            </p>
          }
        </div>
      }

      <div class="grid grid-cols-1 gap-4">
        <div class="space-y-1.5">
          <label
            for="hz-review-reviewer-id"
            class="block text-xs font-semibold uppercase tracking-wider text-slate-700"
          >
            Identificação do revisor <span class="text-rose-600">*</span>
          </label>
          <input
            id="hz-review-reviewer-id"
            type="text"
            formControlName="reviewerId"
            placeholder="ex.: analista.silva"
            autocomplete="username"
            class="block w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 shadow-xs transition focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-500/20 disabled:cursor-not-allowed disabled:bg-slate-100"
          />
          @if (
            form.controls.reviewerId.invalid &&
            (form.controls.reviewerId.touched || form.controls.reviewerId.dirty)
          ) {
            <p class="text-xs font-medium text-rose-700">
              Informe a identificação do revisor responsável pela decisão.
            </p>
          }
        </div>

        <div class="space-y-1.5">
          <label
            for="hz-review-justification"
            class="block text-xs font-semibold uppercase tracking-wider text-slate-700"
          >
            Justificativa operacional <span class="text-rose-600">*</span>
          </label>
          <textarea
            id="hz-review-justification"
            rows="4"
            formControlName="justification"
            placeholder="Documente o racional técnico, as evidências textuais verificadas na narrativa e o motivo da aprovação, correção ou rejeição..."
            class="block w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm leading-relaxed text-slate-900 placeholder:text-slate-400 shadow-xs transition focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-500/20 disabled:cursor-not-allowed disabled:bg-slate-100"
          ></textarea>
          @if (
            form.controls.justification.invalid &&
            (form.controls.justification.touched || form.controls.justification.dirty)
          ) {
            <p class="text-xs font-medium text-rose-700">
              A justificativa é obrigatória para manter a rastreabilidade da revisão humana.
            </p>
          }
        </div>
      </div>

      <div class="flex flex-wrap items-center justify-end gap-3 border-t border-slate-200 pt-4">
        <button
          type="submit"
          [disabled]="!canSubmit()"
          class="inline-flex items-center justify-center gap-2 rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-2 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-500"
        >
          @if (submitting()) {
            <span
              class="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white"
              aria-hidden="true"
            ></span>
            <span>Registrando revisão...</span>
          } @else {
            <span>Registrar revisão humana</span>
          }
        </button>
      </div>
    </form>
  `,
})
export class ReviewDecisionForm {
  private readonly fb = inject(NonNullableFormBuilder);

  readonly submitting = input<boolean>(false);
  readonly currentClassification = input<TaxonomyLabel | null>(null);
  readonly disabled = input<boolean>(false);
  readonly resetTrigger = input<string | number | null>(null);

  readonly submitted = output<CreateHumanReviewRequest>();

  protected readonly decisionOptions = DECISION_OPTIONS;
  protected readonly taxonomyLabels = TAXONOMY_LABELS;

  readonly form = this.fb.group({
    decision: this.fb.control<ReviewDecision>('approved'),
    correctedLabel: this.fb.control<TaxonomyLabel | ''>(''),
    reviewerId: this.fb.control<string>('', [nonBlankValidator]),
    justification: this.fb.control<string>('', [nonBlankValidator]),
  });

  protected readonly selectedDecision = toSignal(
    this.form.controls.decision.valueChanges.pipe(
      startWith(this.form.controls.decision.value),
    ),
    { initialValue: this.form.controls.decision.value },
  );

  private readonly formStatus = toSignal(
    this.form.statusChanges.pipe(startWith(this.form.status)),
    { initialValue: this.form.status },
  );

  protected readonly canSubmit = computed(
    () =>
      !this.submitting() &&
      !this.disabled() &&
      this.formStatus() === 'VALID',
  );

  private lastResetToken: string | number | null = null;

  constructor() {
    this.syncCorrectedLabelValidation(this.form.controls.decision.value);

    this.form.controls.decision.valueChanges
      .pipe(takeUntilDestroyed())
      .subscribe((decision) => {
        this.syncCorrectedLabelValidation(decision);
      });

    effect(() => {
      const token = this.resetTrigger();
      if (token !== null && token !== this.lastResetToken) {
        this.lastResetToken = token;
        this.resetForm();
      }
    });
  }

  selectDecision(decision: ReviewDecision): void {
    if (this.submitting() || this.disabled()) {
      return;
    }
    this.form.controls.decision.setValue(decision);
  }

  resetForm(): void {
    this.form.controls.decision.setValue('approved');
    this.form.controls.correctedLabel.setValue('');
    this.form.controls.correctedLabel.markAsPristine();
    this.form.controls.correctedLabel.markAsUntouched();
    this.form.controls.justification.setValue('');
    this.form.controls.justification.markAsPristine();
    this.form.controls.justification.markAsUntouched();
    this.form.updateValueAndValidity();
  }

  protected onSubmit(): void {
    if (this.submitting() || this.disabled()) {
      return;
    }

    this.form.markAllAsTouched();
    this.form.updateValueAndValidity();

    if (this.form.invalid) {
      return;
    }

    const decision = this.form.controls.decision.value;
    const rawCorrected = this.form.controls.correctedLabel.value;
    const correctedLabel: TaxonomyLabel | null =
      decision === 'corrected' && isTaxonomyLabel(rawCorrected)
        ? rawCorrected
        : null;

    this.submitted.emit({
      decision,
      corrected_label: correctedLabel,
      justification: this.form.controls.justification.value.trim(),
      reviewer_id: this.form.controls.reviewerId.value.trim(),
    });
  }

  protected decisionButtonClasses(decision: ReviewDecision): string {
    const active = this.selectedDecision() === decision;
    const base =
      'w-full rounded-xl border p-3 text-left transition focus:outline-none focus:ring-2 focus:ring-brand-500/40 disabled:cursor-not-allowed disabled:opacity-60';

    if (!active) {
      return `${base} border-slate-200 bg-white text-slate-900 hover:border-slate-300 hover:bg-slate-50`;
    }

    switch (decision) {
      case 'approved':
        return `${base} border-emerald-500 bg-emerald-50/70 text-emerald-950 ring-1 ring-emerald-500`;
      case 'corrected':
        return `${base} border-sky-500 bg-sky-50/70 text-sky-950 ring-1 ring-sky-500`;
      case 'rejected':
        return `${base} border-rose-500 bg-rose-50/70 text-rose-950 ring-1 ring-rose-500`;
    }
  }

  protected decisionIndicatorClasses(decision: ReviewDecision): string {
    const active = this.selectedDecision() === decision;
    if (!active) {
      return 'h-4 w-4 shrink-0 rounded-full border-2 border-slate-300 bg-white';
    }
    switch (decision) {
      case 'approved':
        return 'h-4 w-4 shrink-0 rounded-full border-4 border-emerald-600 bg-white';
      case 'corrected':
        return 'h-4 w-4 shrink-0 rounded-full border-4 border-sky-600 bg-white';
      case 'rejected':
        return 'h-4 w-4 shrink-0 rounded-full border-4 border-rose-600 bg-white';
    }
  }

  private syncCorrectedLabelValidation(decision: ReviewDecision): void {
    const control = this.form.controls.correctedLabel;
    if (decision === 'corrected') {
      control.setValidators([taxonomyLabelValidator]);
    } else {
      control.clearValidators();
      if (control.value !== '') {
        control.setValue('', { emitEvent: false });
      }
      control.markAsPristine();
      control.markAsUntouched();
    }
    control.updateValueAndValidity();
    this.form.updateValueAndValidity();
  }
}
