import { expect, test } from 'vitest';

import { beatLast, lastReps } from './beatLast';

const set = (weight: number, reps: number, type = 'normal') =>
  ({ type, weight, reps, reps_in_reserve: null, note: null, timed: false }) as never;

test('more repetitions at the same weight and the same number of sets is a win', () => {
  const today = [set(60, 11), set(60, 10), set(60, 9)];
  const last = [set(60, 10), set(60, 9), set(60, 9)];
  expect(beatLast(today, last)).toEqual({ now: 30, before: 28, more: 2 });
});

test('a single repetition more counts, warm-ups do not', () => {
  const today = [set(20, 10, 'warmup'), set(60, 10), set(60, 9), set(60, 9)];
  const last = [set(60, 9), set(60, 9), set(60, 9)];
  expect(beatLast(today, last)?.more).toBe(1);
});

test('nothing is said for another weight, another number of sets or no growth', () => {
  expect(beatLast([set(60, 12), set(60, 12), set(55, 12)], [set(60, 10), set(60, 9)])).toBeNull();
  expect(beatLast([set(60, 12), set(60, 12)], [set(60, 10), set(60, 9), set(60, 9)])).toBeNull();
  expect(beatLast([set(62.5, 12), set(62.5, 12)], [set(60, 10), set(60, 9)])).toBeNull();
  expect(beatLast([set(60, 9), set(60, 9)], [set(60, 10), set(60, 9)])).toBeNull();
  expect(beatLast([set(60, 9)], undefined)).toBeNull();
});

test('the last time is told as a line when it was at the weight of today', () => {
  const last = [set(60, 10), set(60, 9), set(60, 9)];
  expect(lastReps(last, 60)).toBe('10, 9, 9');
  expect(lastReps(last, 62.5)).toBeNull();
  expect(lastReps([set(60, 10), set(55, 10)], 60)).toBeNull();
});
