import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ReviewQueueFacade } from './review-queue.facade';
import { buildIncidentDetail, buildQueueItem } from './review-queue.fixtures';

describe('ReviewQueueFacade', () => {
  let facade: ReviewQueueFacade;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        ReviewQueueFacade,
      ],
    });
    facade = TestBed.inject(ReviewQueueFacade);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('pede só a página atual e não carrega detalhes sozinha', () => {
    facade.load({ status: 'all', page: 3, pageSize: 20 });

    const request = httpMock.expectOne(
      (candidate) => candidate.url === '/v1/review-queue',
    );
    expect(request.request.params.get('status')).toBe('all');
    expect(request.request.params.get('limit')).toBe('20');
    expect(request.request.params.get('offset')).toBe('40');

    const item = buildQueueItem();
    request.flush({ items: [item], total: 47 });
    expect(facade.items()).toEqual([item]);
    expect(facade.total()).toBe(47);
    expect(facade.loading()).toBe(false);
    expect(facade.itemsOffset()).toBe(40);

    facade.load({ status: 'all', page: 1, pageSize: 20 });
    expect(facade.items()).toEqual([item]);
    expect(facade.itemsOffset()).toBe(40);
    httpMock
      .expectOne((candidate) => candidate.url === '/v1/review-queue')
      .flush({ items: [item], total: 47 });
    expect(facade.itemsOffset()).toBe(0);
  });

  it('mostra o erro da API e permite tentar de novo', () => {
    facade.load({ status: 'pending', page: 1, pageSize: 10 });
    httpMock
      .expectOne((candidate) => candidate.url === '/v1/review-queue')
      .flush(
        { error: 'review queue lookup failed' },
        { status: 500, statusText: 'Server Error' },
      );
    expect(facade.error()).toContain('review queue lookup failed');

    facade.refresh();
    httpMock
      .expectOne((candidate) => candidate.url === '/v1/review-queue')
      .flush({ items: [], total: 0 });
    expect(facade.error()).toBeNull();
  });

  it('busca o relato completo uma vez e depois só abre e fecha', () => {
    const item = buildQueueItem();
    facade.togglePreview(item);
    expect(facade.preview(item).loading).toBe(true);

    httpMock
      .expectOne('/v1/incidents/ASRS-1001')
      .flush(buildIncidentDetail(item.analysis_version));
    expect(facade.preview(item).expanded).toBe(true);
    expect(facade.preview(item).narrative).toContain('panel latch');

    facade.togglePreview(item);
    expect(facade.preview(item).expanded).toBe(false);
    facade.togglePreview(item);
    expect(facade.preview(item).expanded).toBe(true);
  });

  it('informa a falha ao abrir o relato sem perder a lista', () => {
    const item = buildQueueItem();
    facade.togglePreview(item);
    httpMock
      .expectOne('/v1/incidents/ASRS-1001')
      .flush({ error: 'incident not found' }, { status: 404, statusText: 'Not Found' });
    expect(facade.preview(item).expanded).toBe(false);
    expect(facade.preview(item).error).toContain('incident not found');
  });
});
