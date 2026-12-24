import type { BilingualText, ShowcaseStoryboardFrame, ShowcaseTask } from '../contracts.generated';

export type ShowcaseVerdict = ShowcaseTask['verdict'];
export type ShowcaseStepStatus = ShowcaseStoryboardFrame['status'];
export type ShortLocale = 'en' | 'zh';

export const VERDICT_META: Record<
  ShowcaseVerdict,
  { en: string; zh: string; symbol: string; tone: 'good' | 'info' | 'warn' | 'bad' }
> = {
  solved: { en: 'Solved', zh: '可解决', symbol: '✓', tone: 'good' },
  boosted: { en: 'Assisted', zh: '有辅助', symbol: '↗', tone: 'info' },
  partial: { en: 'Partial', zh: '部分通过', symbol: '◐', tone: 'warn' },
  breaks: { en: 'Missed target', zh: '未达标', symbol: '✕', tone: 'bad' },
};

export const STEP_STATUS_META: Record<
  ShowcaseStepStatus,
  { en: string; zh: string; symbol: string; tone: 'good' | 'info' | 'warn' | 'bad' | 'gt' }
> = {
  orient: { en: 'Orient', zh: '定向观察', symbol: '◎', tone: 'info' },
  on_track: { en: 'On Track', zh: '进展顺利', symbol: '●', tone: 'good' },
  pivot: { en: 'Pivot', zh: '策略转向', symbol: '↻', tone: 'info' },
  drift: { en: 'Drift', zh: '开始偏离', symbol: '△', tone: 'warn' },
  break: { en: 'Break', zh: '关键失效', symbol: '✕', tone: 'bad' },
  pass: { en: 'Pass', zh: '验证通过', symbol: '✓', tone: 'good' },
  gt: { en: 'Reference', zh: '盲评真值', symbol: '◆', tone: 'gt' },
};

export function pickText(text: BilingualText, locale: ShortLocale): string {
  return locale === 'zh' ? text.zh : text.en;
}

export function verdictLabel(verdict: ShowcaseVerdict, locale: ShortLocale): string {
  return VERDICT_META[verdict][locale];
}

export function stepStatusLabel(status: ShowcaseStepStatus, locale: ShortLocale): string {
  return STEP_STATUS_META[status][locale];
}
