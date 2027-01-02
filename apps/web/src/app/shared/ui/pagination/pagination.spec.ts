import { TestBed } from '@angular/core/testing';
import { Pagination, buildPageSlots } from './pagination';

describe('buildPageSlots', () => {
  it('lista tudo quando há poucas páginas', () => {
    expect(buildPageSlots(2, 5)).toEqual([1, 2, 3, 4, 5]);
  });

  it('abre lacunas só quando escondem duas ou mais páginas', () => {
    expect(buildPageSlots(1, 10)).toEqual([1, 2, 3, 4, 5, 'gap-end', 10]);
    expect(buildPageSlots(4, 10)).toEqual([1, 2, 3, 4, 5, 'gap-end', 10]);
    expect(buildPageSlots(5, 10)).toEqual([1, 'gap-start', 4, 5, 6, 'gap-end', 10]);
    expect(buildPageSlots(7, 10)).toEqual([1, 'gap-start', 6, 7, 8, 9, 10]);
    expect(buildPageSlots(10, 10)).toEqual([1, 'gap-start', 6, 7, 8, 9, 10]);
  });
});

describe('Pagination', () => {
  function render(page: number, total: number) {
    const fixture = TestBed.createComponent(Pagination);
    fixture.componentRef.setInput('page', page);
    fixture.componentRef.setInput('pageSize', 10);
    fixture.componentRef.setInput('total', total);
    fixture.detectChanges();
    const host = fixture.nativeElement as HTMLElement;
    const button = (label: string) =>
      host.querySelector<HTMLButtonElement>(`button[aria-label="${label}"]`);
    return { fixture, host, button };
  }

  it('informa o intervalo, marca a página atual e emite as mudanças', () => {
    const { fixture, host, button } = render(5, 47);
    const pages: number[] = [];
    const sizes: number[] = [];
    fixture.componentInstance.pageChange.subscribe((page) => pages.push(page));
    fixture.componentInstance.pageSizeChange.subscribe((size) => sizes.push(size));

    expect(host.textContent).toContain('41–47');
    expect(button('Página 5')?.getAttribute('aria-current')).toBe('page');
    expect(button('Próxima página')?.disabled).toBe(true);

    button('Página anterior')?.click();
    button('Página 5')?.click();
    button('Página 2')?.click();
    expect(pages).toEqual([4, 2]);

    const select = host.querySelector('select');
    if (select === null) {
      throw new Error('Expected page size select');
    }
    select.value = '50';
    select.dispatchEvent(new Event('change'));
    expect(sizes).toEqual([50]);
  });

  it('dispensa os botões quando tudo cabe em uma página', () => {
    expect(render(1, 7).host.querySelector('nav')).toBeNull();
  });
});
