import { ChangeDetectionStrategy, Component, ElementRef, signal, viewChild } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

interface NavItem {
  readonly path: string;
  readonly label: string;
}

const NAV_ITEMS: readonly NavItem[] = [
  {
    path: '/incidents',
    label: 'Incidentes',
  },
  {
    path: '/review-queue',
    label: 'Fila de revisão',
  },
  {
    path: '/overview',
    label: 'Visão geral',
  },
  {
    path: '/ai-operations',
    label: 'Operações de IA',
  },
];

@Component({
  selector: 'hz-app-shell',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, RouterLinkActive, RouterOutlet],
  templateUrl: './app-shell.html',
})
export class AppShell {
  protected readonly navItems = NAV_ITEMS;
  protected readonly mobileMenuOpen = signal(false);
  private readonly content = viewChild.required<ElementRef<HTMLElement>>('content');

  /** Evita a navegação do âncora, que o `<base href>` resolveria para a raiz. */
  protected skipToContent(event: Event): void {
    event.preventDefault();
    this.content().nativeElement.focus();
  }

  protected toggleMobileMenu(): void {
    this.mobileMenuOpen.update((open) => !open);
  }

  protected closeMobileMenu(): void {
    this.mobileMenuOpen.set(false);
  }
}
