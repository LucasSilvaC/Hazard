import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  afterNextRender,
  inject,
  signal,
  viewChild,
} from '@angular/core';
import type { AircraftSceneHandle, AircraftView } from './aircraft-scene';

const VIEW_OPTIONS: readonly { readonly value: AircraftView; readonly label: string }[] = [
  { value: 'perspective', label: 'Perspectiva' },
  { value: 'top', label: 'Planta' },
  { value: 'side', label: 'Perfil' },
  { value: 'front', label: 'Frente' },
];

/** Prancha ilustrativa da aeronave. O three.js só é baixado quando a prancha aparece. */
@Component({
  selector: 'hz-aircraft-plate',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { class: 'block' },
  template: `
    <figure class="flex h-full flex-col border border-slate-200 bg-white">
      <div class="relative min-h-60 flex-1">
        <div
          #stage
          class="absolute inset-0"
          role="img"
          aria-label="Representação tridimensional de uma aeronave comercial"
        ></div>
        @if (unavailable()) {
          <svg
            class="absolute inset-0 h-full w-full p-6 text-slate-500"
            viewBox="0 0 200 190"
            fill="none"
            stroke="currentColor"
            stroke-width="1.25"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M100 4c-6 6-9 14-9 24v40L8 112v9l83-22v50l-27 20v7l36-9 36 9v-7l-27-20V99l83 22v-9l-83-44V28c0-10-3-18-9-24Z" />
          </svg>
        }
      </div>
      @if (!unavailable()) {
        <figcaption class="flex flex-wrap items-center justify-end gap-x-4 gap-y-2 border-t border-slate-200 px-3 py-2 text-xs text-slate-600">
          <span role="group" aria-label="Vista da aeronave" class="inline-flex border border-slate-300">
            @for (option of viewOptions; track option.value) {
              <button
                type="button"
                (click)="show(option.value)"
                [attr.aria-pressed]="view() === option.value"
                [class]="
                  view() === option.value
                    ? 'bg-brand-600 px-2.5 py-1 font-semibold text-white hover:bg-brand-700'
                    : 'bg-white px-2.5 py-1 text-slate-700 hover:bg-slate-100'
                " [class.cursor-pointer]="true"
              >
                {{ option.label }}
              </button>
            }
          </span>
        </figcaption>
      }
    </figure>
  `,
})
export class AircraftPlate {
  protected readonly viewOptions = VIEW_OPTIONS;
  protected readonly view = signal<AircraftView>('perspective');
  protected readonly unavailable = signal(false);

  private readonly stage = viewChild.required<ElementRef<HTMLDivElement>>('stage');
  private scene: AircraftSceneHandle | null = null;
  private destroyed = false;

  constructor() {
    afterNextRender(() => void this.mount());
    inject(DestroyRef).onDestroy(() => {
      this.destroyed = true;
      this.scene?.dispose();
    });
  }

  protected show(view: AircraftView): void {
    this.view.set(view);
    this.scene?.setView(view);
  }

  private async mount(): Promise<void> {
    if (typeof WebGL2RenderingContext === 'undefined') {
      this.unavailable.set(true);
      return;
    }
    try {
      const { mountAircraft } = await import('./aircraft-scene');
      if (!this.destroyed) {
        this.scene = mountAircraft(this.stage().nativeElement);
        this.scene.setView(this.view());
      }
    } catch {
      // Sem WebGL ou sem o módulo, a silhueta estática ocupa o lugar do modelo.
      this.unavailable.set(true);
    }
  }
}
