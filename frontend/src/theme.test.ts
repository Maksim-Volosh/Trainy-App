import { expect, test } from 'vitest';

import { contrast, readableColors } from './theme';

test('keeps a readable theme as it is', () => {
  const theme = {
    bg_color: '#17212b',
    text_color: '#f5f5f5',
    hint_color: '#708499',
    button_color: '#5288c1',
    button_text_color: '#ffffff',
    secondary_bg_color: '#232e3c',
  };
  expect(Object.values(readableColors(theme))).toEqual([
    '#17212b',
    '#f5f5f5',
    '#708499',
    '#5288c1',
    '#ffffff',
    '#232e3c',
  ]);
});

test('replaces dim text, a grey accent and invisible cards of a custom theme', () => {
  const colors = readableColors({
    bg_color: '#0b0b0b',
    text_color: '#666666',
    hint_color: '#aaaaaa',
    button_color: '#555555',
    button_text_color: '#666666',
    secondary_bg_color: '#0b0b0b',
  });
  expect(contrast(colors['--text'], '#0b0b0b')).toBeGreaterThan(14);
  expect(contrast(colors['--hint'], '#0b0b0b')).toBeLessThan(contrast(colors['--text'], '#0b0b0b'));
  expect(contrast(colors['--accent'], '#0b0b0b')).toBeGreaterThan(3);
  expect(contrast(colors['--accent-text'], colors['--accent'])).toBeGreaterThan(3);
  expect(colors['--surface']).not.toBe('#0b0b0b');
});
