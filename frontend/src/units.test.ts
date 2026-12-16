// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';

async function load(unit: string | null, language: string | null) {
  vi.resetModules();
  window.localStorage.clear();
  if (unit) window.localStorage.setItem('trainy.unit', unit);
  if (language) window.localStorage.setItem('trainy.language', language);
  const units = await import('./units');
  const format = await import('./format');
  return { units, format };
}

afterEach(() => window.localStorage.clear());

describe('weight units', () => {
  it('shows kilograms as they are', async () => {
    const { units, format } = await load('kg', 'ru');
    expect(units.toDisplay(62.5)).toBe(62.5);
    expect(format.formatWeight(62.5)).toBe('62,5 кг');
  });

  it('shows pounds, to a tenth, and gives kilograms back to the server', async () => {
    const { units, format } = await load('lb', 'en');
    expect(units.toDisplay(100)).toBe(220.5);
    expect(format.formatWeight(100)).toBe('220.5 lb');
    expect(units.fromDisplay(220.5)).toBeCloseTo(100.02, 2);
    // A typed round number comes back to the same number after a round trip.
    expect(units.toDisplay(units.fromDisplay(135))).toBe(135);
  });

  it('keeps a weight step in whole quarters of a kilogram', async () => {
    const { units } = await load('lb', 'en');
    expect(units.stepFromDisplay(5)).toBe(2.25);
    expect(units.stepFromDisplay(2.5)).toBe(1.25);
  });

  it('turns only the weights of a hint into pounds', async () => {
    const { format } = await load('lb', 'en');
    expect(format.paramText('step', 2.5)).toBe('5.5');
    expect(format.paramText('top', 12)).toBe('12');
  });
});

describe('distance and the language of durations', () => {
  it('keeps kilometres with kilograms', async () => {
    const { units, format } = await load('kg', 'ru');
    expect(units.distanceToDisplay(5)).toBe(5);
    expect(format.formatTimedSet({ reps: 1800, distance_km: 5 }, 'cardio')).toBe(
      '30 мин · 5 км · 6:00 /км',
    );
  });

  it('shows miles with pounds, in English', async () => {
    const { units, format } = await load('lb', 'en');
    expect(units.distanceToDisplay(5)).toBe(3.11);
    expect(units.distanceFromDisplay(3.11)).toBeCloseTo(5, 1);
    expect(format.formatTimedSet({ reps: 1800, distance_km: 5 }, 'cardio')).toBe(
      '30 min · 3.11 mi · 9:39 /mi',
    );
  });
});
