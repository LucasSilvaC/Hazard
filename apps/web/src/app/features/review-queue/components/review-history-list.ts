import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { HumanReview } from '../../../core/contracts';
import {
  StatusBadge,
  formatDateTime,
  reviewDecisionLabel,
  reviewDecisionTone,
  shortId,
} from '../../../shared/ui';

@Component({
  selector: 'hz-review-history-list',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [StatusBadge],
  template: `
    @if (reviews().length === 0) {
      <div class="rounded-xl border border-dashed border-slate-300 bg-slate-50/70 px-4 py-6 text-center">
        <p class="text-sm font-medium text-slate-700">
          Nenhuma revisão humana registrada para esta versão da análise.
        </p>
        <p class="mt-1 text-xs text-slate-500">
          Assim que uma decisão for enviada, ela aparecerá aqui em ordem cronológica preservando o histórico completo.
        </p>
      </div>
    } @else {
      <ol class="space-y-3">
        @for (review of reviews(); track review.review_id) {
          <li class="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex flex-wrap items-center gap-2">
                <hz-status-badge
                  [label]="decisionLabel(review.decision)"
                  [tone]="decisionTone(review.decision)"
                  [dot]="true"
                />
                @if (review.corrected_label) {
                  <span class="inline-flex items-center rounded-full bg-sky-50 px-2.5 py-0.5 text-xs font-semibold text-sky-900 ring-1 ring-inset ring-sky-300/80">
                    Categoria corrigida: {{ review.corrected_label }}
                  </span>
                }
              </div>
              <span
                [title]="review.review_id"
                class="font-mono text-xs text-slate-500"
              >
                #{{ formatShortId(review.review_id) }}
              </span>
            </div>

            <p class="mt-3 whitespace-pre-wrap break-words text-sm leading-relaxed text-slate-800">
              {{ review.justification }}
            </p>

            <div class="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-slate-200/80 pt-2.5 text-xs text-slate-500">
              <span>
                Revisor:
                <strong class="font-semibold text-slate-700">{{ review.reviewer_id }}</strong>
              </span>
              <span>
                Registrada em:
                <time class="font-medium text-slate-700">{{ formatTimestamp(review.created_at) }}</time>
              </span>
            </div>
          </li>
        }
      </ol>
    }
  `,
})
export class ReviewHistoryList {
  readonly reviews = input.required<readonly HumanReview[]>();

  protected readonly decisionLabel = reviewDecisionLabel;
  protected readonly decisionTone = reviewDecisionTone;
  protected readonly formatTimestamp = formatDateTime;
  protected readonly formatShortId = shortId;
}
