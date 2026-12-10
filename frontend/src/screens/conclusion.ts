/** The rules of the engine told as one conclusion, the way a coach would say it. */

import type { Suggestion } from '../api/client';
import { formatNumber, formatWeight } from '../format';
import { t, type TranslationKey } from '../i18n';

type Reason = Suggestion['reasons'][number];

// Rules that keep a weight which was already due to go up.
const HOLDS = [
  'break_hold',
  'rotation_hold',
  'short_sick',
  'short_injury',
  'limit_reached',
] as const;

function params(reason: Reason, suggestion: Suggestion): Record<string, string> {
  const numbers = Object.fromEntries(
    Object.entries(reason.params).map(([key, value]) => [key, formatNumber(Number(value))]),
  );
  return {
    low: `${suggestion.reps_low}`,
    high: `${suggestion.reps_high}`,
    weight: suggestion.weight === null ? '' : formatWeight(suggestion.weight),
    ...numbers,
  };
}

export function conclusion(suggestion: Suggestion): string {
  const { weight, previous_weight: previous } = suggestion;
  // The injury warning is shown apart.
  const reasons = suggestion.reasons.filter((reason) => reason.code !== 'injury_warning');
  const last = reasons.at(-1)!;
  const values = params(last, suggestion);

  if (last.code === 'off_range') {
    // What the usual weight became: less after a long rest, more if it was due to go up.
    const usual = Number(last.params.usual);
    const rest = reasons.find((r) => r.code === 'break_reduce');
    const basis =
      weight !== null && weight < usual && rest
        ? t('coach.off_range_rest', { ...params(rest, suggestion), usual: values.usual })
        : t(
            weight !== null && weight > usual ? 'coach.off_range_more' : 'coach.off_range_usual',
            values,
          );
    return `${t('coach.off_range', values)} ${basis}`;
  }

  const due = Math.max(...reasons.slice(0, -1).map((r) => r.weight ?? -Infinity));
  const held = HOLDS.find((code) => code === last.code);
  if (held && weight !== null && due > weight) {
    return t('coach.held', {
      ...values,
      why: t(`coach.why.${held}`, values),
      due: formatWeight(due),
    });
  }
  if (last.code === 'break_reduce' && previous !== null && previous !== weight) {
    return t('coach.break_reduce_from', { ...values, previous: formatWeight(previous) });
  }
  return t(`coach.${last.code}` as TranslationKey, values);
}
