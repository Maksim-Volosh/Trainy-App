import { expect, test } from 'vitest';

import { plateLine } from './screens/plates';

const gym = { bar: 20, smallest: 1.25 };

test('plates for one side of the bar', () => {
  expect(plateLine(100, gym)).toBe('На сторону: 20 + 20');
  expect(plateLine(62.5, gym)).toBe('На сторону: 20 + 1,25');
});

test('a weight that cannot be made offers the nearest, the lighter one on a tie', () => {
  expect(plateLine(61.25, gym)).toBe('На сторону: 20 (ближайший 60)');
  expect(plateLine(74, { bar: 20, smallest: 2.5 })).toBe('На сторону: 20 + 5 + 2,5 (ближайший 75)');
});

test('the bar alone, and nothing below it', () => {
  expect(plateLine(20, gym)).toBe('Пустой гриф');
  expect(plateLine(15, gym)).toBeNull();
});
