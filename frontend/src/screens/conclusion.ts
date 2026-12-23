/** The engine names the main reason and what a limit took away; this puts them into words. */

import type { Suggestion } from '../api/client';
import { formatDate, formatWeight, paramText, weightText } from '../format';
import { countForm, t, type TranslationKey } from '../i18n';

type Reason = Suggestion['reasons'][number];

/** «1 тренировку», «2 тренировки», «5 тренировок». */
const workoutsWord = (n: number) => t(`workouts.${countForm(n)}`);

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

/** While the weight is new, the next one is not spoken of: the person is getting used to it. */
export const isNewWeight = (suggestion: Suggestion) => NEW_WEIGHT.includes(suggestion.main);

/** The repetitions shown with the suggested weight: «8» on a new weight, otherwise «8–12». */
export function repsText(suggestion: Suggestion): string {
  const { targets } = suggestion;
  if (targets) {
    return targets.mode === 'new'
      ? t('even.from', { reps: `${suggestion.reps_low}` })
      : targets.reps.join(', ');
  }
  if (isNewWeight(suggestion)) return `${suggestion.reps_low}`;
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

/** The words of the main reason, as they are without even targets. */
function plain(suggestion: Suggestion, but = false): string {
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

/** A weight just added by the reps: the words about it name the new one. */
const EARNED: readonly string[] = ['top_reached', 'all_done', 'far_above'];

/** Why no growth is asked for today. */
function carefulKey(suggestion: Suggestion): TranslationKey {
  const { main, flags } = suggestion;
  if (main === 'readiness_hold') return 'even.hold_readiness';
  if (main === 'short_sick') return 'even.hold_sick';
  if (main === 'short_injury' || (main !== 'pain_hold' && flags.includes('injury'))) {
    return 'even.hold_injury';
  }
  return 'even.hold_pain';
}

/** With even targets the words go with the repetitions asked of every set. */
function explainTargets(suggestion: Suggestion, but: boolean): string {
  const targets = suggestion.targets!;
  const { main, weight, next_weight: next, reps_high: high } = suggestion;
  const values = {
    targets: targets.reps.join(', '),
    low: `${suggestion.reps_low}`,
    high: `${targets.ceiling}`,
    base: `${high}`,
    sets: `${suggestion.sets}`,
  };
  if (targets.mode === 'careful') return t(carefulKey(suggestion), values);
  const stuck = suggestion.options.find((option) => option.choice === 'stuck');
  if (stuck) {
    return t('even.stuck', {
      ...values,
      n: `${targets.stale}`,
      workouts: workoutsWord(targets.stale),
      best: `${targets.best}`,
      max: `${targets.ceiling * suggestion.sets}`,
      next: formatWeight(stuck.weight),
    });
  }
  if (targets.mode === 'new') {
    if (EARNED.includes(main)) {
      return t('even.new', { ...values, top: `${high}`, weight: formatWeight(weight!) });
    }
    return `${plain(suggestion, but)} ${t('even.newOther', values)}`;
  }
  const heavier = suggestion.options.find((option) => option.choice === 'weight');
  let said: string;
  if (targets.stalled > 0 && (main === 'add_reps' || main === 'missed_once')) {
    said = t('even.stalled', {
      ...values,
      n: `${targets.stalled}`,
      workouts: workoutsWord(targets.stalled),
    });
  } else if (targets.lowered) said = t('even.lowered', values);
  else if (main === 'more_reps' && heavier) {
    said = t('even.more_reps', {
      ...values,
      step: weightText(heavier.weight - weight!),
      next: formatWeight(heavier.weight),
    });
  } else if (targets.ceiling > high && next != null) {
    said = t('even.bigStep', { ...values, next: formatWeight(next) });
  } else if (targets.filled && (main === 'add_reps' || main === 'sets_short')) {
    said = t('even.filled', values);
  } else if (main === 'add_reps') said = t('even.grow', values);
  else if (main === 'missed_once') said = t('even.missed_once', values);
  else if (main === 'limit_reached') said = t('even.limit', values);
  else said = `${plain(suggestion, but)} ${t('even.aim', values)}`;
  return targets.open_last ? `${said} ${t('even.lastOpen', values)}` : said;
}

function explain(suggestion: Suggestion, but = false): string {
  return suggestion.targets ? explainTargets(suggestion, but) : plain(suggestion, but);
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
