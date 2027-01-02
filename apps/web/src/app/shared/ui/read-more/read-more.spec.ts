import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { ReadMore } from './read-more';

@Component({
  imports: [ReadMore],
  template: `<hz-read-more [collapsedHeight]="100"><p>Relato</p></hz-read-more>`,
})
class Host {}

describe('ReadMore', () => {
  const original = Object.getOwnPropertyDescriptor(
    HTMLElement.prototype,
    'offsetHeight',
  );

  afterEach(() => {
    if (original) {
      Object.defineProperty(HTMLElement.prototype, 'offsetHeight', original);
    }
  });

  async function render(height: number): Promise<HTMLElement> {
    Object.defineProperty(HTMLElement.prototype, 'offsetHeight', {
      configurable: true,
      get: () => height,
    });
    const fixture = TestBed.createComponent(Host);
    fixture.autoDetectChanges();
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  it('mostra conteúdo curto inteiro, sem botão', async () => {
    const host = await render(150);
    expect(host.querySelector('button')).toBeNull();
    expect(host.querySelector<HTMLElement>('hz-read-more > div')?.style.maxHeight).toBe('');
  });

  it('recolhe conteúdo longo e alterna ao clicar', async () => {
    const host = await render(600);
    const button = host.querySelector('button');
    const body = host.querySelector<HTMLElement>('hz-read-more > div');
    expect(body?.style.maxHeight).toBe('100px');
    expect(button?.getAttribute('aria-expanded')).toBe('false');

    button?.click();
    await TestBed.tick();
    expect(body?.style.maxHeight).toBe('');
    expect(button?.textContent).toContain('Ler menos');
  });
});
