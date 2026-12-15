import type { History, Status } from './api/client';
import { t } from './i18n';

const dayFormat = new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'long' });
const dateFormat = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
});

/** `day` is a calendar date like 2024-11-05, independent of the time zone.
 * The current year is left out. */
export function formatDate(day: string): string {
  const [year, month, date] = day.split('-').map(Number);
  const format = year === new Date().getFullYear() ? dayFormat : dateFormat;
  return format.format(new Date(year, month - 1, date)).replace(/\sг\.$/, '');
}

const weekdayFormat = new Intl.DateTimeFormat('ru-RU', {
  weekday: 'short',
  day: 'numeric',
  month: 'long',
});

/** A coming date with its weekday: "пт, 11 декабря". */
export function formatWeekday(day: string): string {
  const [year, month, date] = day.split('-').map(Number);
  return weekdayFormat.format(new Date(year, month - 1, date));
}

/** The phone's calendar date as YYYY-MM-DD. */
export function today(): string {
  const now = new Date();
  const two = (value: number) => `${value}`.padStart(2, '0');
  return `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
}

/** The progress verdict in words; a decline and standing still say since when. */
export function formatStatus(status: Status, since?: string | null): string {
  if (since && (status === 'decline' || status === 'holding' || status === 'plateau'))
    return t(`status.${status}Since`, { date: formatDate(since) });
  return t(`status.${status}`);
}

export function formatNumber(value: number): string {
  return value.toLocaleString('ru-RU');
}

/** Negative weights are the help of an assisting machine. */
export function formatWeight(weight: number): string {
  return weight < 0
    ? t('weight.help', { weight: formatNumber(-weight) })
    : t('weight.kg', { weight: formatNumber(weight) });
}

export function formatSet(set: Pick<History['sets'][number], 'type' | 'weight' | 'reps'>): string {
  const text = `${set.weight.toLocaleString('ru-RU')}×${set.reps}`;
  return set.type === 'work' ? text : `${text} (${t(`set.${set.type}`)})`;
}

const timeFormat = new Intl.DateTimeFormat('ru-RU', { hour: '2-digit', minute: '2-digit' });

/** The phone's time of a server timestamp. */
export function formatTime(moment: string): string {
  return timeFormat.format(new Date(moment));
}

/** 75 → "1:15"; hours appear only when needed. */
export function formatClock(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds));
  const two = (value: number) => `${value}`.padStart(2, '0');
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor(total / 60) % 60;
  return hours ? `${hours}:${two(minutes)}:${two(total % 60)}` : `${minutes}:${two(total % 60)}`;
}

/** A typed number with a comma or a dot; null when it is not one. */
export function parseNumber(value: string): number | null {
  const number = Number(value.trim().replace(',', '.'));
  return value.trim() === '' || !Number.isFinite(number) ? null : number;
}

/** How long the history is, in the largest whole unit: "≈ 13 мес.", "≈ 5 нед.", "9 дн.". */
export function spanText(first: string, last: string): string {
  const days = Math.max(1, Math.round((Date.parse(last) - Date.parse(first)) / 86_400_000) + 1);
  if (days >= 60) return t('import.spanMonths', { count: `${Math.round(days / 30.4)}` });
  if (days >= 14) return t('import.spanWeeks', { count: `${Math.round(days / 7)}` });
  return t('import.spanDays', { count: `${days}` });
}
