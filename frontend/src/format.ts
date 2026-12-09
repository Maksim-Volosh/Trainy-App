import type { History } from './api/client';
import { t } from './i18n';

const dateFormat = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
});

/** `day` is a calendar date like 2024-11-05, independent of the time zone. */
export function formatDate(day: string): string {
  const [year, month, date] = day.split('-').map(Number);
  return dateFormat.format(new Date(year, month - 1, date));
}

/** The phone's calendar date as YYYY-MM-DD. */
export function today(): string {
  const now = new Date();
  const two = (value: number) => `${value}`.padStart(2, '0');
  return `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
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

export function formatSet(set: History['sets'][number]): string {
  const text = `${set.weight.toLocaleString('ru-RU')}×${set.reps}`;
  return set.type === 'work' ? text : `${text} (${t(`set.${set.type}`)})`;
}
