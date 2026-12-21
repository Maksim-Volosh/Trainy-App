/** The engine names the main reason and what a limit took away; this puts them into words. */

import type { Suggestion } from '../api/client';
import { formatDate, formatWeight, paramText } from '../format';
import { getLanguage, t, type TranslationKey } from '../i18n';

type Reason = Suggestion['reasons'][number];

/** «1 тренировку», «2 тренировки», «5 тренировок». */
function workoutsWord(n: number): string {
  if (getLanguage() === 'en') return t(n === 1 ? 'workouts.one' : 'workouts.many');
  const last = n % 10;
  const tens = n % 100;
  if (last === 1 && tens !== 11) return t('workouts.one');
  if (last >= 2 && last <= 4 && (tens < 12 || tens > 14)) return t('workouts.few');
  return t('workouts.many');
}

function params(reason: Reason, suggestion: Suggestion): Record<string, string> {
  const numbers = Object.fromEntries(
    Object.entries(reason.params).map(([key, value]) => [
      key,
      key === 'day' ? formatDate(value) : paramText(key, value),
    ]),
  );
  return {
    workouts: workoutsWord(Number(reason.params.n)),
    low: `${suggestion.reps_low}`,
    high: `${suggestion.reps_high}`,
    weight: suggestion.weight === null ? '' : formatWeight(suggestion.weight),
    ...numbers,
  };
}

/** A weight just added, or still being got used to: the goal is the bottom of the range. */
const NEW_WEIGHT: readonly string[] = [
  'top_reached',
  'all_done',
  'too_easy',
  'far_above',
  'new_weight_again',
  'missed_growing',
];

/** The repetitions shown with the suggested weight: «8» on a new weight, otherwise «8–12». */
export function repsText(suggestion: Suggestion): string {
  if (NEW_WEIGHT.includes(suggestion.main)) return `${suggestion.reps_low}`;
  return `${suggestion.reps_low}–${suggestion.reps_high}`;
}

export function mainReason(suggestion: Suggestion): Reason {
  return [...suggestion.reasons].reverse().find((reason) => reason.code === suggestion.main)!;
}

/** Some texts have a shorter version for when a number is not known. */
function textKey(reason: Reason, but = false): TranslationKey {
  if (reason.code === 'break_reduce' && but) {
    return reason.params.before ? 'coach.break_reduce_but' : 'coach.break_reduce_short_but';
  }
  if (reason.code === 'break_reduce' && !reason.params.before) return 'coach.break_reduce_short';
  if (reason.code === 'more_reps' && !reason.params.percent) return 'coach.more_reps_zero';
  if (reason.code === 'add_reps' && reason.params.after) return 'coach.add_reps_after_failure';
  if (reason.code === 'missed_once' && reason.params.best) return 'coach.missed_once_before';
  if (reason.code === 'pain_hold' && reason.params.before) return 'coach.pain_back';
  return `coach.${reason.code}`;
}

/** In a ladder only its heavy set has to reach the top, and the words say so. */
const LADDER: Partial<Record<Reason['code'], TranslationKey>> = {
  add_reps: 'coach.ladder_add_reps',
  sets_short: 'coach.ladder_add_reps',
  top_reached: 'coach.ladder_top',
};

/** A heavier weight than the suggested one may be offered unless something hurts. */
export function offeredWouldBe(suggestion: Suggestion): number | null {
  const hurts = suggestion.main === 'pain_hold' || suggestion.flags.includes('injury');
  return hurts ? null : suggestion.would_be;
}

function explain(suggestion: Suggestion, but = false): string {
  const main = mainReason(suggestion);
  const ladder = suggestion.scheme === 'pyramid' ? LADDER[main.code] : undefined;
  const said = t(ladder ?? textKey(main, but), params(main, suggestion));
  const off = suggestion.reasons.find((reason) => reason.code === 'off_range');
  if (!off) return said;
  const values = params(off, suggestion);
  const usual = t('coach.off_range', values);
  if (main !== off) {
    const rest = main.code === 'break_reduce';
    return `${usual} ${rest ? t('coach.off_range_rest', params(main, suggestion)) : said}`;
  }
  return suggestion.weight !== null && suggestion.weight > Number(off.params.usual)
    ? `${usual} ${t('coach.off_range_more', values)}`
    : usual;
}

export function conclusion(suggestion: Suggestion): string {
  const wouldBe = offeredWouldBe(suggestion);
  if (wouldBe === null) return explain(suggestion);
  // After a break the weight that would have been is told first, as what the last workouts earned.
  const earned = suggestion.reasons.some((r) => r.code === 'top_reached' || r.code === 'all_done');
  if (suggestion.main === 'break_reduce' && earned) {
    const would = t('coach.break_would_add', {
      would_be: formatWeight(wouldBe),
      high: `${suggestion.reps_high}`,
    });
    return `${would} ${explain(suggestion, true)}`;
  }
  const without = t('coach.would_be', { would_be: formatWeight(wouldBe) });
  return `${explain(suggestion)} ${without}`;
}
