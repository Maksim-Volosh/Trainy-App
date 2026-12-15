import { describe, expect, it } from 'vitest';

import { en } from './en';
import { ru } from './ru';

const placeholders = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();

describe('English texts', () => {
  it('cover every Russian key', () => {
    const missing = Object.keys(ru).filter((key) => !(key in en));
    expect(missing).toEqual([]);
  });

  it('have the same {placeholders} as the Russian ones', () => {
    const different = Object.entries(en)
      .filter(([key, text]) => {
        const ruText = ru[key as keyof typeof ru];
        const known = (list: (string | undefined)[]) => list.filter((n) => n !== 'unit');
        return (
          JSON.stringify(known(placeholders(ruText))) !== JSON.stringify(known(placeholders(text)))
        );
      })
      .map(([key]) => key);
    expect(different).toEqual([]);
  });
});
