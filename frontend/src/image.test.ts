import { describe, expect, it } from 'vitest';

import { fitSize } from './image';

describe('fitSize', () => {
  it('shrinks the long side to the limit and keeps the proportions', () => {
    expect(fitSize(4000, 3000)).toEqual({ width: 800, height: 600 });
    expect(fitSize(3000, 4000)).toEqual({ width: 600, height: 800 });
  });

  it('never makes a small picture bigger', () => {
    expect(fitSize(300, 200)).toEqual({ width: 300, height: 200 });
  });
});
