import type { History } from '../api/client';
import { countForm, t } from '../i18n';

type Set = History['sets'][number];

/** The working sets of a workout: the weight when it is one for all of them, and the reps. */
export function sameWeight(sets: Set[]): { weight: number; reps: number[] } | null {
  const working = sets.filter((set) => set.type !== 'warmup' && !set.timed);
  if (!working.length || working.some((set) => set.weight !== working[0].weight)) return null;
  return { weight: working[0].weight, reps: working.map((set) => set.reps) };
}

const sum = (reps: number[]) => reps.reduce((total, rep) => total + rep, 0);

/** The latest workout to compare with: a light week was meant to be less. */
export const lastFull = (recent: History[]) => recent.find((entry) => !entry.light_week);

/** How many repetitions more than the last time: only at one weight and with as many sets. */
export function beatLast(today: Set[], last: Set[] | undefined) {
  const now = sameWeight(today);
  const before = last && sameWeight(last);
  if (!now || !before || now.weight !== before.weight || now.reps.length !== before.reps.length) {
    return null;
  }
  const more = sum(now.reps) - sum(before.reps);
  return more > 0 ? { now: sum(now.reps), before: sum(before.reps), more } : null;
}

/** The praise in words; without «Молодец!» where the line above has already said it. */
export function beatText(beat: { now: number; more: number }, praised = false): string {
  const fact = t('done.beat', {
    now: `${beat.now}`,
    word: t(`reps.${countForm(beat.now)}`),
    more: `${beat.more}`,
  });
  return praised ? fact : `${t('done.praise')} ${fact}`;
}

/** The last time as a line of reps, when it was at the weight asked for. */
export function lastReps(last: Set[] | undefined, weight: number | null): string | null {
  const before = last && sameWeight(last);
  if (!before || weight === null || before.weight !== weight) return null;
  return before.reps.join(', ');
}
