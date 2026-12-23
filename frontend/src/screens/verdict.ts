/** The last word on an exercise with even targets, worked out by the server. */

import type { WorkoutExercise } from '../api/client';
import { formatWeight } from '../format';
import { countForm, t, type TranslationKey } from '../i18n';

type Verdict = NonNullable<WorkoutExercise['verdict']>;

const PRAISED: readonly Verdict['code'][] = [
  'raise',
  'raise_easy',
  'raise_next',
  'goal_met',
  'new_taken',
];

export interface VerdictLines {
  text: string;
  /** Said after it when the last set went over the ceiling. */
  over: string | null;
  praise: boolean;
}

export function verdictLines(verdict: Verdict): VerdictLines {
  const { code, params } = verdict;
  const weight = (value: string | undefined) =>
    value === undefined ? '' : formatWeight(Number(value));
  const values = {
    ...params,
    next: weight(params.next),
    weight: weight(params.weight),
    word: t(`reps.${countForm(Number(params.total ?? 0))}`),
  };
  const key: TranslationKey =
    code === 'raise_held' && params.why === 'sick' ? 'verdict.raise_held_sick' : `verdict.${code}`;
  // Close to the top the next weight is a choice, told once the result is.
  const more = params.try && (code === 'goal_met' || code === 'same');
  const text = t(key, values);
  return {
    text: more ? `${text} ${t('verdict.try', { next: weight(params.try) })}` : text,
    over: params.over ? t('verdict.over', { reps: params.over, high: params.high }) : null,
    praise: PRAISED.includes(code),
  };
}
