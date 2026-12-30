import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  computed,
  inject,
  signal,
} from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { HealthFacade } from '../../core/state/health.facade';
import { formatDateTime } from '../../shared/ui/formatters';

type NavIcon = 'incidents' | 'review' | 'overview' | 'ai-ops';

interface NavItem {
  readonly path: string;
  readonly label: string;
  readonly description: string;
  readonly icon: NavIcon;
}

const NAV_ITEMS: readonly NavItem[] = [
  {
    path: '/incidents',
    label: 'Incidentes',
    description: 'Relatos ASRS, jobs e evidências',
    icon: 'incidents',
  },
  {
    path: '/review-queue',
    label: 'Fila de revisão',
    description: 'Revisão humana e auditoria',
    icon: 'review',
  },
  {
    path: '/overview',
    label: 'Visão geral',
    description: 'Tendências e indicadores',
    icon: 'overview',
  },
  {
    path: '/ai-operations',
    label: 'Operações de IA',
    description: 'FinOps, cache e versões',
    icon: 'ai-ops',
  },
];

@Component({
  selector: 'hz-app-shell',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [RouterLink, RouterLinkActive, RouterOutlet],
  template: `
    <div class="flex min-h-screen flex-col bg-slate-50 text-slate-900 lg:flex-row">
      <header class="flex items-center justify-between border-b border-slate-800 bg-cockpit-950 px-4 py-3 text-slate-100 lg:hidden">
        <a routerLink="/overview" class="flex items-center gap-2.5">
          <img
            src="assets/hazard-icon.svg"
            alt="Hazard"
            class="h-7 w-auto shrink-0"
          />
          <div>
            <p class="text-sm font-bold tracking-tight text-white">Hazard</p>
            <p class="text-[11px] text-slate-400">Segurança Operacional · ASRS</p>
          </div>
        </a>

        <div class="flex items-center gap-3">
          <span
            class="inline-flex items-center gap-1.5 rounded-full bg-slate-900 px-2.5 py-1 text-xs font-medium text-slate-200 ring-1 ring-slate-700/80"
          >
            <span [class]="healthDotClasses()" aria-hidden="true"></span>
            <span>{{ healthShortLabel() }}</span>
          </span>
          <button
            type="button"
            (click)="toggleMobileMenu()"
            [attr.aria-expanded]="mobileMenuOpen()"
            aria-label="Alternar menu de navegação"
            class="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-700 bg-slate-900 text-slate-200 transition hover:bg-slate-800"
          >
            <svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true">
              @if (mobileMenuOpen()) {
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 18 18 6M6 6l12 12" />
              } @else {
                <path stroke-linecap="round" stroke-linejoin="round" d="M3.75 6.75h16.5M3.75 12h16.5m-16.5 5.25h16.5" />
              }
            </svg>
          </button>
        </div>
      </header>

      <aside
        [class]="
          mobileMenuOpen()
            ? 'flex w-full flex-col justify-between border-b border-slate-800 bg-cockpit-950 text-slate-100 lg:sticky lg:top-0 lg:flex lg:h-screen lg:w-72 lg:shrink-0 lg:border-r lg:border-b-0'
            : 'hidden w-full flex-col justify-between border-b border-slate-800 bg-cockpit-950 text-slate-100 lg:sticky lg:top-0 lg:flex lg:h-screen lg:w-72 lg:shrink-0 lg:border-r lg:border-b-0'
        "
      >
        <div class="flex flex-col">
          <div class="hidden items-center gap-3 border-b border-slate-800/80 px-5 py-5 lg:flex">
            <img
              src="assets/hazard-icon.svg"
              alt="Hazard"
              class="h-8 w-auto shrink-0"
            />
            <div class="min-w-0">
              <p class="text-base font-bold tracking-tight text-white">Hazard</p>
              <p class="truncate text-xs text-slate-400">
                Segurança Operacional · ASRS
              </p>
            </div>
          </div>

          <nav aria-label="Navegação principal" class="space-y-1 px-3 py-4">
            <p class="px-3 pb-2 text-[11px] font-semibold uppercase tracking-widest text-slate-500">
              Operação
            </p>
            @for (item of navItems; track item.path) {
              <a
                [routerLink]="item.path"
                routerLinkActive="bg-slate-800/90 text-white ring-1 ring-slate-700/80"
                [routerLinkActiveOptions]="{ exact: false }"
                (click)="closeMobileMenu()"
                class="group flex items-start justify-between gap-2 rounded-xl px-3 py-2.5 text-sm text-slate-300 transition hover:bg-slate-900 hover:text-white"
              >
                <span class="flex items-start gap-3">
                  <span class="mt-0.5 text-slate-400 transition group-hover:text-brand-400">
                    @switch (item.icon) {
                      @case ('incidents') {
                        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true">
                          <path stroke-linecap="round" stroke-linejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z" />
                        </svg>
                      }
                      @case ('review') {
                        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true">
                          <path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75 11.25 15 15 9.75M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z" />
                        </svg>
                      }
                      @case ('overview') {
                        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true">
                          <path stroke-linecap="round" stroke-linejoin="round" d="M3 13.125C3 12.504 3.504 12 4.125 12h2.25c.621 0 1.125.504 1.125 1.125v6.75C7.5 20.496 6.996 21 6.375 21h-2.25A1.125 1.125 0 0 1 3 19.875v-6.75ZM9.75 8.625c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125v11.25c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 0 1-1.125-1.125V8.625ZM16.5 4.125c0-.621.504-1.125 1.125-1.125h2.25C20.496 3 21 3.504 21 4.125v15.75c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 0 1-1.125-1.125V4.125Z" />
                        </svg>
                      }
                      @case ('ai-ops') {
                        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true">
                          <path stroke-linecap="round" stroke-linejoin="round" d="M8.25 3v1.5M4.5 8.25H3m18 0h-1.5M4.5 12H3m18 0h-1.5m-15 3.75H3m18 0h-1.5M8.25 19.5V21M12 3v1.5m0 15V21m3.75-18v1.5m0 15V21m-9-1.5h10.5a2.25 2.25 0 0 0 2.25-2.25V6.75a2.25 2.25 0 0 0-2.25-2.25H6.75A2.25 2.25 0 0 0 4.5 6.75v10.5a2.25 2.25 0 0 0 2.25 2.25Zm.75-12h9v9h-9v-9Z" />
                        </svg>
                      }
                    }
                  </span>
                  <span class="min-w-0">
                    <span class="block font-semibold leading-tight">{{ item.label }}</span>
                    <span class="mt-0.5 block text-xs text-slate-400">{{ item.description }}</span>
                  </span>
                </span>
              </a>
            }
          </nav>
        </div>

        <div class="border-t border-slate-800/80 p-4">
          <div class="rounded-xl border border-slate-800 bg-slate-900/90 p-3.5">
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-2">
                <span [class]="healthDotClasses()" aria-hidden="true"></span>
                <span class="text-xs font-semibold text-slate-100">
                  {{ healthLabel() }}
                </span>
              </div>
              <button
                type="button"
                (click)="refreshHealth()"
                [disabled]="health.status() === 'checking'"
                class="rounded-md border border-slate-700 bg-slate-800 px-2 py-1 text-[11px] font-medium text-slate-200 transition hover:bg-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                Atualizar
              </button>
            </div>
            <p class="mt-2 font-mono text-[11px] text-slate-400">
              GET /healthz · {{ formattedLastChecked() }}
            </p>
            @if (health.errorMessage()) {
              <p class="mt-1.5 text-[11px] leading-snug text-rose-300">
                {{ health.errorMessage() }}
              </p>
            }
          </div>
        </div>
      </aside>

      <div class="flex min-w-0 flex-1 flex-col">
        <main class="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <router-outlet />
        </main>
      </div>
    </div>
  `,
})
export class AppShell implements OnInit {
  protected readonly health = inject(HealthFacade);
  protected readonly navItems = NAV_ITEMS;
  protected readonly mobileMenuOpen = signal(false);

  protected readonly healthLabel = computed(() => {
    switch (this.health.status()) {
      case 'online':
        return 'API operacional';
      case 'offline':
        return 'API indisponível';
      default:
        return 'Verificando API';
    }
  });

  protected readonly healthShortLabel = computed(() => {
    switch (this.health.status()) {
      case 'online':
        return 'Online';
      case 'offline':
        return 'Offline';
      default:
        return 'Verificando';
    }
  });

  protected readonly healthDotClasses = computed(() => {
    switch (this.health.status()) {
      case 'online':
        return 'h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.75)]';
      case 'offline':
        return 'h-2 w-2 rounded-full bg-rose-500';
      default:
        return 'h-2 w-2 animate-pulse rounded-full bg-amber-400';
    }
  });

  protected readonly formattedLastChecked = computed(() =>
    formatDateTime(this.health.lastCheckedAt()),
  );

  ngOnInit(): void {
    this.health.refresh();
  }

  protected refreshHealth(): void {
    this.health.refresh();
  }

  protected toggleMobileMenu(): void {
    this.mobileMenuOpen.update((open) => !open);
  }

  protected closeMobileMenu(): void {
    this.mobileMenuOpen.set(false);
  }
}
