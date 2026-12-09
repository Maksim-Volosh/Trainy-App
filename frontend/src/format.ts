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

export function formatSet(set: History['sets'][number]): string {
  const text = `${set.weight.toLocaleString('ru-RU')}×${set.reps}`;
  return set.type === 'work' ? text : `${text} (${t(`set.${set.type}`)})`;
}
