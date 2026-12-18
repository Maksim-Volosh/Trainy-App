import { createContext } from 'react';

import { weightText } from '../format';
import { t } from '../i18n';

// The plates a usual gym has: 20, 10, 5, 2.5 and 1.25 (no 25 or 15).
const PLATES = [20, 10, 5, 2.5, 1.25];

export interface Gym {
  bar: number;
  smallest: number;
}

/** The user's bar and smallest plate; null while unknown. */
export const GymContext = createContext<Gym | null>(null);

/** What to put on each side of the bar; null when the weight is below the bar. */
export function plateLine(weight: number, { bar, smallest }: Gym): string | null {
  if (weight < bar) return null;
  // The nearest the smallest plate allows; on a tie the lighter one.
  const side = Math.ceil((weight - bar) / 2 / smallest - 0.5) * smallest;
  const total = bar + side * 2;
  let left = side;
  const plates: string[] = [];
  for (const plate of PLATES.filter((p) => p >= smallest)) {
    while (left >= plate - 1e-9) {
      plates.push(weightText(plate));
      left -= plate;
    }
  }
  const text = plates.length ? t('plates.side', { plates: plates.join(' + ') }) : t('plates.empty');
  return Math.abs(total - weight) < 1e-9
    ? text
    : t('plates.nearest', { text, weight: weightText(total) });
}
