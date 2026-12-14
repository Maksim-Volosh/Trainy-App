// @vitest-environment jsdom
import { expect, test } from 'vitest';

import { ACCENTS, applyAccent } from './accent';

const TEXT_ON_ACCENT = '#17110c';
const BACKGROUNDS = ['#0d0c0b', '#171513', '#211e1b'];

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((at) => {
    const part = parseInt(hex.slice(at, at + 2), 16) / 255;
    return part <= 0.04045 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
const contrast = (a: string, b: string) => {
  const [low, high] = [luminance(a), luminance(b)].sort((x, y) => x - y);
  return (high + 0.05) / (low + 0.05);
};

test('every colour is readable with the text on it and as text on the page', () => {
  expect(Object.keys(ACCENTS)).toHaveLength(4);
  for (const colour of Object.values(ACCENTS)) {
    for (const other of [TEXT_ON_ACCENT, ...BACKGROUNDS]) {
      expect(contrast(colour, other)).toBeGreaterThanOrEqual(4.5);
    }
  }
});

test('the default colour is left to the stylesheet', () => {
  const style = document.documentElement.style;
  applyAccent('orange');
  expect(style.getPropertyValue('--accent')).toBe(ACCENTS.orange);
  applyAccent('blue');
  expect(style.getPropertyValue('--accent')).toBe('');
});
