import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  TestRequest,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter, withComponentInputBinding } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { routes } from '../../app.routes';
import { buildIncidentDetail, buildQueueItem } from './review-queue.fixtures';

const VERSION = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';

describe('fila e relatório de revisão', () => {
  let harness: RouterTestingHarness;
  let http: HttpTestingController;

  beforeEach(async () => {
    TestBed.configureTestingModule({
      providers: [
        provideRouter(routes, withComponentInputBinding()),
        provideHttpClient(),
        provideHttpClientTesting(),
      ],
    });
    harness = await RouterTestingHarness.create();
    http = TestBed.inject(HttpTestingController);
  });

  function expectQueue(offset: string | null): TestRequest {
    return http.expectOne(
      (request) =>
        request.url === '/v1/review-queue' &&
        request.params.get('offset') === offset,
    );
  }

  async function settle(): Promise<void> {
    await harness.fixture.whenStable();
    harness.detectChanges();
  }

  function host(): HTMLElement {
    return harness.fixture.nativeElement as HTMLElement;
  }

  it('leva ao relatório guardando a posição e pagina pela URL', async () => {
    await harness.navigateByUrl('/review-queue?status=all&page=2');
    expectQueue('10').flush({
      items: [buildQueueItem({ analysis_version: VERSION })],
      total: 47,
    });
    await settle();

    expect(host().querySelector('ol a')?.getAttribute('href')).toBe(
      `/review-queue/ASRS-1001/${VERSION}?status=all&pos=11`,
    );
    expect(host().textContent).toContain('11–20');

    host()
      .querySelector<HTMLButtonElement>('button[aria-label="Página 3"]')
      ?.click();
    await settle();
    expect(TestBed.inject(Router).url).toBe('/review-queue?status=all&page=3');
    expectQueue('20').flush({ items: [], total: 47 });
    http.verify();
  });

  it('volta à última página quando a atual deixa de existir', async () => {
    await harness.navigateByUrl('/review-queue?page=9');
    expectQueue('80').flush({ items: [], total: 12 });
    await settle();
    expect(TestBed.inject(Router).url).toBe('/review-queue?page=2');
    expectQueue('10').flush({ items: [buildQueueItem()], total: 12 });
    http.verify();
  });

  it('abre o relatório, destaca a citação e oferece a volta à página certa', async () => {
    const scrolled: Element[] = [];
    Element.prototype.scrollIntoView = function (this: Element): void {
      scrolled.push(this);
    };
    await harness.navigateByUrl(
      `/review-queue/ASRS-1001/${VERSION}?status=all&pos=11`,
    );
    http.expectOne('/v1/incidents/ASRS-1001').flush(buildIncidentDetail(VERSION));
    expectQueue('8').flush({
      items: [buildQueueItem({ analysis_version: VERSION })],
      total: 47,
    });
    await settle();

    const back = Array.from(host().querySelectorAll('a')).find((link) =>
      link.textContent?.includes('Fila de revisão') &&
      link.getAttribute('href')?.includes('page='),
    );
    expect(back?.getAttribute('href')).toBe('/review-queue?status=all&page=2');

    const quote = Array.from(
      host().querySelectorAll<HTMLButtonElement>('button[aria-pressed]'),
    ).find((button) => button.textContent?.includes('panel latch'));
    quote?.click();
    await settle();
    expect(scrolled[0]?.textContent).toBe('2panel latch remained loose');
    expect(quote?.getAttribute('aria-pressed')).toBe('true');

    const firstMark = Array.from(host().querySelectorAll('mark')).find((mark) =>
      mark.textContent?.startsWith('1'),
    );
    firstMark?.click();
    await settle();
    expect(scrolled[1]?.getAttribute('data-item')).toBe('1');
    expect(scrolled[1]?.textContent).toContain('Procedure');
    expect(quote?.getAttribute('aria-pressed')).toBe('false');
    http.verify();
  });
});
