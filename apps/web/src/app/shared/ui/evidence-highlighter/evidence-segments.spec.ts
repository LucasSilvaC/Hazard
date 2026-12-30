import { TestBed } from '@angular/core/testing';
import { Evidence } from '../../../core/contracts';
import { EvidenceHighlighter } from './evidence-highlighter';
import { buildNarrativeSegments } from './evidence-segments';

describe('buildNarrativeSegments', () => {
  it('matches exact start/end offsets even when the same phrase repeats', () => {
    const narrative = 'Bolt loose on left panel. Later found bolt loose again.';
    const secondOffset = narrative.lastIndexOf('bolt loose');
    const evidences: readonly Evidence[] = [
      {
        quote: 'bolt loose',
        start: secondOffset,
        end: secondOffset + 'bolt loose'.length,
      },
    ];

    const result = buildNarrativeSegments(narrative, evidences, 'bolt loose');

    expect(result.matchedCount).toBe(1);
    expect(result.unmatchedQuotes).toEqual([]);
    expect(result.segments.map((s) => s.text).join('')).toBe(narrative);

    const highlighted = result.segments.filter((s) => s.highlighted);
    expect(highlighted).toHaveLength(1);
    expect(highlighted[0]?.start).toBe(secondOffset);
    expect(highlighted[0]?.active).toBe(true);
  });

  it('falls back to exact substring search when offsets are null or omitted', () => {
    const narrative = 'Inspection checklist was skipped during night shift.';
    const evidences: readonly Evidence[] = [
      { quote: 'checklist was skipped', start: null, end: null },
    ];

    const result = buildNarrativeSegments(narrative, evidences);

    expect(result.matchedCount).toBe(1);
    expect(result.unmatchedQuotes).toEqual([]);
    expect(result.segments.map((s) => s.text).join('')).toBe(narrative);

    const highlighted = result.segments.filter((s) => s.highlighted);
    expect(highlighted).toHaveLength(1);
    expect(highlighted[0]?.text).toBe('checklist was skipped');
    expect(highlighted[0]?.active).toBe(false);
  });

  it('deduplicates identical quotes and merges overlapping ranges without duplicating text', () => {
    const narrative = 'Mechanic left wrench inside cowling after torque check.';
    const evidences: readonly Evidence[] = [
      { quote: 'left wrench inside', start: null, end: null },
      { quote: 'left wrench inside', start: null, end: null },
      { quote: 'wrench inside cowling', start: null, end: null },
    ];

    const result = buildNarrativeSegments(
      narrative,
      evidences,
      'wrench inside cowling',
    );

    expect(result.matchedCount).toBe(2);
    expect(result.unmatchedQuotes).toEqual([]);
    expect(result.segments.map((s) => s.text).join('')).toBe(narrative);

    const activeText = result.segments
      .filter((s) => s.active)
      .map((s) => s.text)
      .join('');
    expect(activeText).toBe('wrench inside cowling');
  });

  it('reports unmatched quotes when a cited excerpt is absent from the narrative', () => {
    const narrative = 'Hydraulic pressure dropped during taxi.';
    const evidences: readonly Evidence[] = [
      { quote: 'Hydraulic pressure dropped', start: 0, end: 26 },
      { quote: 'engine flameout at cruise', start: null, end: null },
    ];

    const result = buildNarrativeSegments(narrative, evidences);

    expect(result.matchedCount).toBe(1);
    expect(result.unmatchedQuotes).toEqual(['engine flameout at cruise']);
    expect(result.segments.map((s) => s.text).join('')).toBe(narrative);
  });

  it('keeps HTML-like strings as safe plain text and never injects executable elements', async () => {
    const narrative = 'Alert tag <script>alert(1)</script> observed in log.';
    const evidences: readonly Evidence[] = [
      { quote: '<script>alert(1)</script>', start: null, end: null },
    ];

    const result = buildNarrativeSegments(narrative, evidences);
    expect(result.matchedCount).toBe(1);
    expect(result.segments.map((s) => s.text).join('')).toBe(narrative);

    await TestBed.configureTestingModule({
      imports: [EvidenceHighlighter],
    }).compileComponents();

    const fixture = TestBed.createComponent(EvidenceHighlighter);
    fixture.componentRef.setInput('narrative', narrative);
    fixture.componentRef.setInput('evidences', evidences);
    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;
    expect(host.querySelector('script')).toBeNull();
    expect(host.querySelector('mark')?.textContent).toBe(
      '<script>alert(1)</script>',
    );
  });
});
