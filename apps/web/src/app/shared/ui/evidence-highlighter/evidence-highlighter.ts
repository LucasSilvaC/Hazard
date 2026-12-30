import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { Evidence } from '../../../core/contracts';
import { buildNarrativeSegments } from './evidence-segments';

@Component({
  selector: 'hz-evidence-highlighter',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
        <span class="font-semibold uppercase tracking-wider text-slate-500">
          Narrativa original verificável
        </span>
        @if (evidences().length > 0) {
          <span class="inline-flex items-center gap-1.5 font-medium text-slate-700">
            <span class="h-2.5 w-2.5 rounded-xs bg-amber-300 ring-1 ring-amber-500/70" aria-hidden="true"></span>
            <span>
              {{ result().matchedCount }}
              {{ result().matchedCount === 1 ? 'trecho localizado' : 'trechos localizados' }}
            </span>
          </span>
        }
      </div>

      @if (evidences().length === 0) {
        <div class="rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-600">
          {{ emptyMessage() }}
        </div>
      }

      @if (result().unmatchedQuotes.length > 0) {
        <div
          role="alert"
          class="rounded-lg border border-amber-300 bg-amber-50 px-3.5 py-3 text-xs text-amber-950"
        >
          <p class="font-semibold text-amber-950">
            Evidência textual não localizada literalmente na narrativa
          </p>
          <p class="mt-1 text-amber-900">
            Os trechos citados abaixo não correspondem exatamente ao texto desta versão da narrativa:
          </p>
          <ul class="mt-2 list-disc space-y-1 pl-5 font-mono text-amber-950">
            @for (quote of result().unmatchedQuotes; track quote) {
              <li class="break-words">{{ quote }}</li>
            }
          </ul>
        </div>
      }

      <div class="rounded-xl border border-slate-200 bg-slate-50/70 p-4 font-mono text-sm leading-relaxed text-slate-800 whitespace-pre-wrap break-words">
        @for (segment of result().segments; track segment.start) {
          @if (segment.highlighted) {
            <mark
              [class]="
                segment.active
                  ? 'rounded bg-amber-300 px-0.5 font-semibold text-slate-950 ring-2 ring-amber-600'
                  : 'rounded bg-amber-100 px-0.5 text-slate-950 ring-1 ring-amber-300'
              "
            >{{ segment.text }}</mark>
          } @else {
            <span>{{ segment.text }}</span>
          }
        }
      </div>
    </div>
  `,
})
export class EvidenceHighlighter {
  readonly narrative = input.required<string>();
  readonly evidences = input<readonly Evidence[]>([]);
  readonly activeQuote = input<string | null>(null);
  readonly emptyMessage = input<string>(
    'Nenhuma evidência textual foi vinculada a esta visualização.',
  );

  protected readonly result = computed(() =>
    buildNarrativeSegments(
      this.narrative(),
      this.evidences(),
      this.activeQuote(),
    ),
  );
}
