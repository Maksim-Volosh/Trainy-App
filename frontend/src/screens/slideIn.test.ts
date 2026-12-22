import { expect, test } from 'vitest';

import { slideDistance } from './slideIn';

test('the button slides from its place in the card, or from the edge of the screen', () => {
  expect(slideDistance(760, 700, 800)).toBe(60);
  expect(slideDistance(1200, 700, 800)).toBe(100);
});

test('a button that is where it was does not move', () => {
  expect(slideDistance(500, 500, 800)).toBe(0);
  expect(slideDistance(1200, 1200, 800)).toBe(0);
});
