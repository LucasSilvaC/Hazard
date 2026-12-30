import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export type BadgeTone =
  | 'neutral'
  | 'info'
  | 'success'
  | 'warning'
  | 'danger'
  | 'accent';

const TONE_CLASSES: Readonly<Record<BadgeTone, string>> = {
  neutral: 'bg-slate-100 text-slate-700 ring-slate-300/80',
  info: 'bg-sky-50 text-sky-800 ring-sky-300/80',
  success: 'bg-emerald-50 text-emerald-800 ring-emerald-300/80',
  warning: 'bg-amber-50 text-amber-900 ring-amber-300/90',
  danger: 'bg-rose-50 text-rose-800 ring-rose-300/80',
  accent: 'bg-brand-50 text-brand-700 ring-brand-200',
};

const DOT_CLASSES: Readonly<Record<BadgeTone, string>> = {
  neutral: 'bg-slate-500',
  info: 'bg-sky-600',
  success: 'bg-emerald-600',
  warning: 'bg-amber-500',
  danger: 'bg-rose-600',
  accent: 'bg-brand-600',
};

@Component({
  selector: 'hz-status-badge',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <span [class]="badgeClasses()">
      @if (dot()) {
        <span [class]="dotClasses()" aria-hidden="true"></span>
      }
      <span>{{ label() }}</span>
    </span>
  `,
})
export class StatusBadge {
  readonly label = input.required<string>();
  readonly tone = input<BadgeTone>('neutral');
  readonly dot = input<boolean>(false);

  protected readonly badgeClasses = computed(
    () =>
      `inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold tracking-tight ring-1 ring-inset ${TONE_CLASSES[this.tone()]}`,
  );

  protected readonly dotClasses = computed(
    () => `h-1.5 w-1.5 shrink-0 rounded-full ${DOT_CLASSES[this.tone()]}`,
  );
}
