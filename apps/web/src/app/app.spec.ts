import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { HttpTestingController } from '@angular/common/http/testing';
import { Router } from '@angular/router';
import { App } from './app';
import { routes } from './app.routes';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter(routes), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  it('creates the root application shell host', () => {
    const fixture = TestBed.createComponent(App);
    expect(fixture.componentInstance).toBeTruthy();
  });

  it('opens overview at the root with all four modules available', async () => {
    const harness = await RouterTestingHarness.create();
    await harness.navigateByUrl('/');
    expect(TestBed.inject(Router).url).toBe('/overview');
    const host: HTMLElement = harness.fixture.nativeElement;
    const links = Array.from(host.querySelectorAll('nav a')).map((link) =>
      link.getAttribute('href'),
    );
    expect(links).toEqual([
      '/incidents',
      '/review-queue',
      '/overview',
      '/ai-operations',
    ]);
    expect(host.textContent).not.toContain('Parte 2');
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('/healthz').flush({ status: 'ok' });
    http.expectOne((request) => request.url === '/v1/overview').flush({
      window_days: 30,
      totals: {
        total_reports: 0,
        total_narratives: 0,
        total_analyses: 0,
        completed_analyses: 0,
        review_required_analyses: 0,
        pending_review_count: 0,
        reviewed_analyses_count: 0,
        active_jobs_count: 0,
        failed_jobs_count: 0,
      },
      taxonomy_distribution: [],
      review_decisions: { approved: 0, corrected: 0, rejected: 0 },
      daily_series: [],
    });
    http.verify();
  });
});
