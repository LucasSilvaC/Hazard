import { ChangeDetectionStrategy, Component } from '@angular/core';

/** Gravador de voo em CSS 3D (estilos em `styles/elementos-3d.css`). */
@Component({
  selector: 'hz-flight-recorder',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { class: 'hz-recorder block', 'aria-hidden': 'true' },
  template: `
    <div class="hz-recorder__body">
      @for (part of parts; track part) {
        <div [class]="'hz-recorder__box hz-recorder__box--' + part">
          <div class="hz-recorder__face hz-recorder__face--front">
            @if (part === 'main') {
              <div class="hz-recorder__plate"></div>
            }
          </div>
          <div class="hz-recorder__face hz-recorder__face--right"></div>
          <div class="hz-recorder__face hz-recorder__face--top"></div>
        </div>
      }
    </div>
  `,
})
export class FlightRecorder {
  protected readonly parts = ['base', 'main', 'memory'] as const;
}

/** Horizonte artificial em CSS 3D (estilos em `styles/elementos-3d.css`). */
@Component({
  selector: 'hz-artificial-horizon',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { class: 'hz-horizon block', 'aria-hidden': 'true' },
  template: `
    <div class="hz-horizon__case">
      <div class="hz-horizon__ball"></div>
      <div class="hz-horizon__aircraft"></div>
    </div>
  `,
})
export class ArtificialHorizon {}
