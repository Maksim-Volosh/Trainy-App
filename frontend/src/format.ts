import type { History, Status } from './api/client';
import { locale, t } from './i18n';
import { distanceToDisplay, toDisplay } from './units';

const dayFormat = new Intl.DateTimeFormat(locale(), { day: 'numeric', month: 'long' });
const dateFormat = new Intl.DateTimeFormat(locale(), {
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

const weekdayFormat = new Intl.DateTimeFormat(locale(), {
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
  return value.toLocaleString(locale());
}

/** A weight in kilograms as the number shown in the unit the user chose. */
export const weightText = (kg: number): string => formatNumber(toDisplay(kg));

/** The values of a hint that are weights, in kilograms; the others are plain numbers. */
const WEIGHT_PARAMS = new Set([
  'step',
  'careful',
  'usual',
  'last',
  'before',
  'after',
  'heavy',
  'keep',
  'done_weight',
  'weight',
  'would_be',
  'now',
  'new',
  'former',
]);

export const paramText = (key: string, value: string | number): string =>
  WEIGHT_PARAMS.has(key) ? weightText(Number(value)) : formatNumber(Number(value));

/** Negative weights are the help of an assisting machine. */
export function formatWeight(weight: number): string {
  return weight < 0
    ? t('weight.help', { weight: weightText(-weight) })
    : t('weight.kg', { weight: weightText(weight) });
}

export function formatSet(set: Pick<History['sets'][number], 'type' | 'weight' | 'reps'>): string {
  const text = `${weightText(set.weight)}×${set.reps}`;
  return set.type === 'work' ? text : `${text} (${t(`set.${set.type}`)})`;
}

const timeFormat = new Intl.DateTimeFormat(locale(), { hour: '2-digit', minute: '2-digit' });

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

export type RecordKind = 'weighted' | 'time' | 'cardio' | 'reps' | 'flex';

/** Seconds as people say them: «45 с», «20 мин», «1 ч 5 мин». */
export function formatDuration(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = seconds % 60;
  if (hours > 0)
    return minutes
      ? `${hours} ${t('unit.hours')} ${minutes} ${t('unit.minutes')}`
      : `${hours} ${t('unit.hours')}`;
  if (minutes > 0)
    return rest
      ? `${minutes} ${t('unit.minutes')} ${rest} ${t('unit.seconds')}`
      : `${minutes} ${t('unit.minutes')}`;
  return `${rest} ${t('unit.seconds')}`;
}

/** Seconds per shown distance unit (kilometre or mile) as «5:43 /км». */
export function paceText(secondsPerUnit: number): string {
  const each = Math.round(secondsPerUnit);
  return `${Math.floor(each / 60)}:${`${each % 60}`.padStart(2, '0')} ${t('unit.perKm')}`;
}

/** The time of one kilometre (or mile): «5:43 /км»; nothing without a distance. */
export function formatPace(seconds: number, km: number | null | undefined): string | null {
  if (!km || km <= 0 || seconds <= 0) return null;
  return paceText(seconds / distanceToDisplay(km));
}

/** A set of a time or cardio exercise: «20 мин · 3,5 км · 5:43 /км». */
export function formatTimedSet(
  set: { reps: number; distance_km?: number | null; timed?: boolean },
  kind: RecordKind,
): string {
  // Repetitions only, or a set of a "repetitions or time" exercise done by count.
  if (kind === 'reps' || (kind === 'flex' && !set.timed))
    return `${set.reps} ${t('unit.repsShort')}`;
  const parts = [formatDuration(set.reps)];
  if (kind === 'cardio' && set.distance_km) {
    parts.push(`${formatNumber(distanceToDisplay(set.distance_km))} ${t('unit.km')}`);
    const pace = formatPace(set.reps, set.distance_km);
    if (pace) parts.push(pace);
  }
  return parts.join(' · ');
}
