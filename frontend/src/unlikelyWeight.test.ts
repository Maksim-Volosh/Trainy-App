import { expect, test } from 'vitest';

import { unlikelyWeight } from './screens/ExerciseBlock';

const work = (weight: number) => ({ type: 'work' as const, weight });

test('a weight far above or below the last working one is asked about', () => {
  expect(unlikelyWeight(work(600), 60, 'total')).toBe(true);
  expect(unlikelyWeight(work(90), 60, 'total')).toBe(true);
  expect(unlikelyWeight(work(6), 60, 'total')).toBe(true);
});

test('an ordinary change is not asked about', () => {
  expect(unlikelyWeight(work(80), 60, 'total')).toBe(false);
  expect(unlikelyWeight(work(30), 60, 'total')).toBe(false);
  expect(unlikelyWeight(work(62.5), 60, 'total')).toBe(false);
});

test('warm-ups, drop sets, a first time and assisted exercises are not asked about', () => {
  expect(unlikelyWeight({ type: 'warmup', weight: 20 }, 60, 'total')).toBe(false);
  expect(unlikelyWeight({ type: 'drop', weight: 20 }, 60, 'total')).toBe(false);
  expect(unlikelyWeight(work(600), null, 'total')).toBe(false);
  expect(unlikelyWeight(work(-40), -10, 'assisted')).toBe(false);
  expect(unlikelyWeight(work(0), 10, 'added')).toBe(false);
});
