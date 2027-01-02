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
  templateUrl: './review-decision-form.html',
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
        return `${base} border-emerald-500 bg-emerald-50/70 text-emerald-950 ring-1 ring-emerald-500 hover:bg-emerald-100`;
      case 'corrected':
        return `${base} border-sky-500 bg-sky-50/70 text-sky-950 ring-1 ring-sky-500 hover:bg-sky-100`;
      case 'rejected':
        return `${base} border-rose-500 bg-rose-50/70 text-rose-950 ring-1 ring-rose-500 hover:bg-rose-100`;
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
