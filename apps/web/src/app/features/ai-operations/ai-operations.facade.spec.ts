import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { AiOperationsFacade } from './ai-operations.facade';
import { emptyOperations, populatedOperations } from './ai-operations.fixtures';

describe('AiOperationsFacade', () => {
  let facade: AiOperationsFacade;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), AiOperationsFacade],
    });
    facade = TestBed.inject(AiOperationsFacade);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('loads all profiles and derives remaining budget from the persisted rows', () => {
    facade.load();
    expect(facade.loading()).toBe(true);
    const request = http.expectOne('/v1/ai-operations');
    request.flush(populatedOperations());
    expect(facade.loading()).toBe(false);
    expect(facade.remaining()).toBe(4);
    expect(facade.profiles()).toEqual(['deterministic.v1', 'other.v1']);
    expect(facade.isEmpty()).toBe(false);
    expect(facade.loadedAt()).toBeInstanceOf(Date);
  });

  it('cancels obsolete profile requests and refreshes the selected profile', () => {
    facade.load();
    const obsolete = http.expectOne('/v1/ai-operations');
    facade.setProfile('other.v1');
    expect(obsolete.cancelled).toBe(true);
    http.expectOne('/v1/ai-operations?profile_id=other.v1').flush(emptyOperations());
    expect(facade.profileId()).toBe('other.v1');
    expect(facade.isEmpty()).toBe(true);
    facade.load();
    http.expectOne('/v1/ai-operations?profile_id=other.v1').flush(emptyOperations());
  });

  it('shows API errors and recovers on retry', () => {
    facade.load();
    http
      .expectOne('/v1/ai-operations')
      .flush({ error: 'database unavailable' }, { status: 503, statusText: 'Unavailable' });
    expect(facade.error()).toContain('database unavailable');
    expect(facade.loading()).toBe(false);
    facade.load();
    expect(facade.error()).toBeNull();
    http.expectOne('/v1/ai-operations').flush(populatedOperations());
    expect(facade.data()?.inference_summary.cache_entries).toBe(3);
  });

  it('preserves a budget-only view and exposes persisted overrun flags', () => {
    const populated = populatedOperations();
    const empty = emptyOperations();
    facade.load();
    http
      .expectOne('/v1/ai-operations')
      .flush({
        ...empty,
        budgets: populated.budgets.map((budget) => ({ ...budget, overrun: true })),
      });
    expect(facade.isEmpty()).toBe(false);
    expect(facade.overrunBudgets()).toHaveLength(1);
  });

  it('cancels an in-flight request when its component scope is destroyed', () => {
    facade.load();
    const request = http.expectOne('/v1/ai-operations');
    TestBed.resetTestingModule();
    expect(request.cancelled).toBe(true);
  });
});
