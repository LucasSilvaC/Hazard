import { ComponentFixture, TestBed } from '@angular/core/testing';
import { CreateHumanReviewRequest } from '../../../core/contracts';
import { ReviewDecisionForm } from './review-decision-form';

describe('ReviewDecisionForm', () => {
  let fixture: ComponentFixture<ReviewDecisionForm>;
  let component: ReviewDecisionForm;
  let emitted: CreateHumanReviewRequest[];

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ReviewDecisionForm],
    }).compileComponents();

    fixture = TestBed.createComponent(ReviewDecisionForm);
    component = fixture.componentInstance;
    emitted = [];
    component.submitted.subscribe((payload) => {
      emitted.push(payload);
    });
    fixture.detectChanges();
  });

  function submitForm(): void {
    const formElement = (fixture.nativeElement as HTMLElement).querySelector(
      'form',
    );
    expect(formElement).not.toBeNull();
    formElement?.dispatchEvent(new Event('submit'));
    fixture.detectChanges();
  }

  function submitButton(): HTMLButtonElement {
    const button = (fixture.nativeElement as HTMLElement).querySelector(
      'button[type="submit"]',
    );
    if (!(button instanceof HTMLButtonElement)) {
      throw new Error('Expected submit button element');
    }
    return button;
  }

  it('blocks submission when reviewer_id or justification is empty or blank', () => {
    expect(submitButton().disabled).toBe(true);

    submitForm();
    expect(emitted).toHaveLength(0);

    component.form.controls.reviewerId.setValue('   ');
    component.form.controls.justification.setValue('   ');
    fixture.detectChanges();

    expect(submitButton().disabled).toBe(true);
    submitForm();
    expect(emitted).toHaveLength(0);
  });

  it('requires corrected_label only when decision is corrected', () => {
    component.form.controls.reviewerId.setValue('analista.silva');
    component.form.controls.justification.setValue(
      'Trecho confirma desvio de procedimento.',
    );
    fixture.detectChanges();

    expect(submitButton().disabled).toBe(false);

    component.selectDecision('corrected');
    fixture.detectChanges();

    const selectEl = (fixture.nativeElement as HTMLElement).querySelector(
      '#hz-review-corrected-label',
    );
    expect(selectEl).not.toBeNull();
    expect(submitButton().disabled).toBe(true);

    submitForm();
    expect(emitted).toHaveLength(0);

    component.form.controls.correctedLabel.setValue('Procedure');
    fixture.detectChanges();

    expect(submitButton().disabled).toBe(false);

    submitForm();
    expect(emitted).toEqual([
      {
        decision: 'corrected',
        corrected_label: 'Procedure',
        justification: 'Trecho confirma desvio de procedimento.',
        reviewer_id: 'analista.silva',
      },
    ]);
  });

  it('emits corrected_label as null for approved and rejected decisions', () => {
    component.form.controls.reviewerId.setValue('  analista.costa  ');
    component.form.controls.justification.setValue(
      '  Evidência verificada diretamente no relato.  ',
    );
    fixture.detectChanges();

    submitForm();
    expect(emitted).toEqual([
      {
        decision: 'approved',
        corrected_label: null,
        justification: 'Evidência verificada diretamente no relato.',
        reviewer_id: 'analista.costa',
      },
    ]);

    component.selectDecision('corrected');
    component.form.controls.correctedLabel.setValue('Aircraft');
    fixture.detectChanges();

    component.selectDecision('rejected');
    fixture.detectChanges();

    const selectEl = (fixture.nativeElement as HTMLElement).querySelector(
      '#hz-review-corrected-label',
    );
    expect(selectEl).toBeNull();

    submitForm();
    expect(emitted).toHaveLength(2);
    expect(emitted[1]).toEqual({
      decision: 'rejected',
      corrected_label: null,
      justification: 'Evidência verificada diretamente no relato.',
      reviewer_id: 'analista.costa',
    });
  });

  it('resets justification and decision when resetTrigger changes', () => {
    component.selectDecision('corrected');
    component.form.controls.correctedLabel.setValue('Human Factors');
    component.form.controls.reviewerId.setValue('analista.silva');
    component.form.controls.justification.setValue('Fadiga mencionada no relato.');
    fixture.detectChanges();

    fixture.componentRef.setInput('resetTrigger', 'rev-1');
    fixture.detectChanges();

    expect(component.form.controls.decision.value).toBe('approved');
    expect(component.form.controls.correctedLabel.value).toBe('');
    expect(component.form.controls.justification.value).toBe('');
    expect(component.form.controls.reviewerId.value).toBe('analista.silva');
    expect(submitButton().disabled).toBe(true);
  });
});
