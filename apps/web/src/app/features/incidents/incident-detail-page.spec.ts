import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { ComponentRef } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { AnalysisProfile, IncidentDetail } from '../../core/contracts';
import { IncidentDetailPage } from './incident-detail-page';

const BASE_PROFILES: readonly AnalysisProfile[] = [
  {
    profile_id: 'deterministic.v1',
    max_attempts: 3,
    lease_seconds: 30,
    retry_delay_seconds: 1,
  },
];

function buildCompletedIncident(): IncidentDetail {
  const narrative =
    'The mechanic reported fatigue after a double shift. The panel fasteners were left loose.';
  return {
    report_id: 'synthetic-maintenance-1',
    acn: '900101',
    narratives: [
      {
        report_id: 'synthetic-maintenance-1',
        narrative_version: 'synthetic.v1',
        source_revision: 'asrs.synthetic.2026',
        group_id: 'synthetic-group-1',
        narrative_sha256:
          '35728cf340059567d37ab2aa928d905c7337dd6f5821849bff0944aca5036a4c',
        narrative,
      },
    ],
    jobs: [
      {
        job_id: '11111111-1111-4111-8111-111111111111',
        report_id: 'synthetic-maintenance-1',
        narrative_version: 'synthetic.v1',
        profile_id: 'deterministic.v1',
        state: 'succeeded',
        attempt_count: 1,
        max_attempts: 3,
        created_at: '2026-01-10T10:00:00Z',
        updated_at: '2026-01-10T10:00:04Z',
        available_at: '2026-01-10T10:00:00Z',
        lease_expires_at: null,
        last_error: null,
        analysis_version: '22222222-2222-4222-8222-222222222222',
      },
    ],
    analyses: [
      {
        job_id: '11111111-1111-4111-8111-111111111111',
        analysis_version: '22222222-2222-4222-8222-222222222222',
        narrative_version: 'synthetic.v1',
        profile_id: 'deterministic.v1',
        created_at: '2026-01-10T10:00:04Z',
        result: {
          schema_version: 'analysis-result.v1',
          execution_id: '33333333-3333-4333-8333-333333333333',
          input: {
            report_id: 'synthetic-maintenance-1',
            group_id: 'synthetic-group-1',
            narrative_version: 'synthetic.v1',
            narrative_sha256:
              '35728cf340059567d37ab2aa928d905c7337dd6f5821849bff0944aca5036a4c',
          },
          graph_version: 'graph.v1',
          graph_config: {},
          prompt_version: 'prompt.v1',
          prompt_sha256: 'abc123',
          inference_config: {},
          retrieval: {
            index: { mode: 'bm25', status: 'ok' },
            cases: [
              {
                report_id: 'asrs-similar-77',
                group_id: 'maintenance-group',
                narrative_version: 'v1',
                score: 0.875,
              },
            ],
          },
          status: 'completed',
          evidence_semantics: 'not_assessed',
          published: {
            schema_version: 'analysis-proposal.v1',
            report_id: 'synthetic-maintenance-1',
            narrative_version: 'synthetic.v1',
            narrative_sha256:
              '35728cf340059567d37ab2aa928d905c7337dd6f5821849bff0944aca5036a4c',
            disposition: 'determined',
            classification: {
              label: 'Human Factors',
              evidence: [
                {
                  quote: 'The mechanic reported fatigue after a double shift.',
                  start: 0,
                  end: 51,
                },
              ],
            },
            factors: [
              {
                statement: 'Fadiga operacional após turno dobrado',
                evidence: [
                  {
                    quote: 'The panel fasteners were left loose.',
                    start: 52,
                    end: 88,
                  },
                ],
              },
            ],
            uncertainty_reasons: [],
          },
          review_reasons: [],
          errors: [],
          attempts: [],
        },
        reviews: [
          {
            review_id: '44444444-4444-4444-8444-444444444444',
            report_id: 'synthetic-maintenance-1',
            analysis_version: '22222222-2222-4222-8222-222222222222',
            decision: 'corrected',
            corrected_label: 'Procedure',
            justification:
              'Falta de verificação final dos fixadores configura desvio de procedimento.',
            reviewer_id: 'analista.helena',
            created_at: '2026-01-10T12:00:00Z',
          },
        ],
      },
    ],
  };
}

function buildReviewRequiredIncident(): IncidentDetail {
  return {
    report_id: 'asrs-ambiguous-2',
    acn: '900202',
    narratives: [
      {
        report_id: 'asrs-ambiguous-2',
        narrative_version: 'v1',
        source_revision: 'asrs.2026.01',
        group_id: 'maintenance-group',
        narrative_sha256:
          'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
        narrative: 'Brief note without enough operational detail.',
      },
    ],
    jobs: [],
    analyses: [
      {
        job_id: '55555555-5555-4555-8555-555555555555',
        analysis_version: '66666666-6666-4666-8666-666666666666',
        narrative_version: 'v1',
        profile_id: 'deterministic.v1',
        created_at: '2026-01-11T08:00:00Z',
        result: {
          schema_version: 'analysis-result.v1',
          execution_id: '77777777-7777-4777-8777-777777777777',
          input: {
            report_id: 'asrs-ambiguous-2',
            group_id: 'maintenance-group',
            narrative_version: 'v1',
            narrative_sha256:
              'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
          },
          graph_version: 'graph.v1',
          graph_config: {},
          prompt_version: 'prompt.v1',
          prompt_sha256: 'def456',
          inference_config: {},
          retrieval: {},
          status: 'review_required',
          evidence_semantics: 'not_assessed',
          published: null,
          review_reasons: ['insufficient_textual_evidence', 'ambiguous_root_cause'],
          errors: [],
          attempts: [],
        },
        reviews: [],
      },
    ],
  };
}

describe('IncidentDetailPage', () => {
  let httpMock: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [IncidentDetailPage],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
      ],
    }).compileComponents();

    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('renders completed engine output separately from human reviews, displays evidence_semantics notice, and toggles activeQuote highlight', async () => {
    const fixture = TestBed.createComponent(IncidentDetailPage);
    const ref: ComponentRef<IncidentDetailPage> = fixture.componentRef;
    ref.setInput('reportId', 'synthetic-maintenance-1');
    fixture.detectChanges();

    httpMock
      .expectOne('/v1/analysis-profiles')
      .flush({ items: BASE_PROFILES });
    httpMock
      .expectOne('/v1/incidents/synthetic-maintenance-1')
      .flush(buildCompletedIncident());

    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;
    const engineSection = host.querySelector(
      'section[aria-label="Análise original do motor"]',
    );
    const reviewsSection = host.querySelector(
      'section[aria-label="Revisões humanas registradas"]',
    );

    expect(engineSection).not.toBeNull();
    expect(reviewsSection).not.toBeNull();
    expect(engineSection?.textContent).toContain('Human Factors');
    expect(engineSection?.textContent).toContain(
      'Correspondência textual verificada; sustentação semântica não avaliada automaticamente.',
    );
    expect(engineSection?.textContent).toContain('asrs-similar-77');
    expect(engineSection?.textContent).not.toContain('analista.helena');

    const jobRow = host.querySelector('section[aria-label="Histórico de jobs"] tbody tr');
    expect(jobRow?.textContent).toContain('deterministic.v1');
    expect(jobRow?.textContent).toContain('1/3');

    expect(reviewsSection?.textContent).toContain('analista.helena');
    expect(reviewsSection?.textContent).toContain('Procedure');
    expect(reviewsSection?.textContent).toContain(
      'Falta de verificação final dos fixadores configura desvio de procedimento.',
    );

    const quoteButtons = Array.from(
      engineSection?.querySelectorAll('button[aria-pressed]') ?? [],
    );
    expect(quoteButtons.length).toBe(2);

    const firstButton = quoteButtons[0] as HTMLButtonElement | undefined;
    expect(firstButton).toBeDefined();
    expect(firstButton?.getAttribute('aria-pressed')).toBe('false');

    firstButton?.click();
    fixture.detectChanges();

    expect(firstButton?.getAttribute('aria-pressed')).toBe('true');
    const activeMark = host.querySelector('hz-evidence-highlighter mark.bg-amber-300');
    expect(activeMark?.textContent).toBe(
      'The mechanic reported fatigue after a double shift.',
    );

    firstButton?.click();
    fixture.detectChanges();

    expect(firstButton?.getAttribute('aria-pressed')).toBe('false');
    expect(
      host.querySelector('hz-evidence-highlighter mark.bg-amber-300'),
    ).toBeNull();
  });

  it('renders review_required with published null, review reasons, empty retrieval note, and review queue link', async () => {
    const fixture = TestBed.createComponent(IncidentDetailPage);
    fixture.componentRef.setInput('reportId', 'asrs-ambiguous-2');
    fixture.detectChanges();

    httpMock
      .expectOne('/v1/analysis-profiles')
      .flush({ items: BASE_PROFILES });
    httpMock
      .expectOne('/v1/incidents/asrs-ambiguous-2')
      .flush(buildReviewRequiredIncident());

    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;
    const engineSection = host.querySelector(
      'section[aria-label="Análise original do motor"]',
    );
    const reviewsSection = host.querySelector(
      'section[aria-label="Revisões humanas registradas"]',
    );

    expect(engineSection?.textContent).toContain('published: null');
    expect(engineSection?.textContent).toContain(
      'insufficient_textual_evidence',
    );
    expect(engineSection?.textContent).toContain('ambiguous_root_cause');
    expect(host.querySelector('section[aria-label="Histórico de jobs"]')?.textContent).toContain(
      'Nenhum job de análise foi agendado para este incidente.',
    );
    expect(engineSection?.textContent).toContain(
      'Nenhum caso semelhante recuperado ou retrieval desabilitado para este perfil.',
    );

    const reviewQueueLink = reviewsSection?.querySelector(
      'a[href*="/review-queue"]',
    ) as HTMLAnchorElement | null;
    expect(reviewQueueLink).not.toBeNull();
    expect(reviewQueueLink?.getAttribute('href')).toContain(
      '/66666666-6666-4666-8666-666666666666',
    );
  });
});
