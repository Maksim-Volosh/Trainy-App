import { describe, expect, it } from 'vitest';

import { CENTERED, cropRegion } from './image';

describe('cropRegion', () => {
  it('shows the middle of a wide photo at full frame height', () => {
    const region = cropRegion(4000, 2000, CENTERED);
    expect(region.sh).toBe(2000);
    expect(region.sw).toBeCloseTo(2666.67, 1);
    expect(region.sx).toBeCloseTo(666.67, 1);
    expect(region.sy).toBe(0);
  });

  it('shows the whole of a photo with the shape of the frame', () => {
    expect(cropRegion(1600, 1200, CENTERED)).toEqual({ sx: 0, sy: 0, sw: 1600, sh: 1200 });
  });

  it('zooms in on the chosen centre and never leaves the photo', () => {
    expect(cropRegion(1600, 1200, { zoom: 2, cx: 0.5, cy: 0.5 })).toEqual({
      sx: 400,
      sy: 300,
      sw: 800,
      sh: 600,
    });
    expect(cropRegion(1600, 1200, { zoom: 2, cx: 0, cy: 1 })).toEqual({
      sx: 0,
      sy: 600,
      sw: 800,
      sh: 600,
    });
  });

  it('keeps the zoom between one and the maximum', () => {
    expect(cropRegion(1600, 1200, { zoom: 0.2, cx: 0.5, cy: 0.5 }).sw).toBe(1600);
    expect(cropRegion(1600, 1200, { zoom: 99, cx: 0.5, cy: 0.5 }).sw).toBe(400);
  });
});
