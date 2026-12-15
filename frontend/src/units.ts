/** Weights are stored and calculated in kilograms; pounds are only how they are shown and typed. */
export type WeightUnit = 'kg' | 'lb';

const STORAGE_KEY = 'trainy.unit';
const POUNDS_PER_KG = 2.20462262185;

function stored(): string | null {
  return typeof window === 'undefined' ? null : window.localStorage.getItem(STORAGE_KEY);
}

function initialUnit(): WeightUnit {
  const saved = stored();
  if (saved === 'kg' || saved === 'lb') return saved;
  // The first start: pounds for Telegram in American English, kilograms elsewhere.
  return (typeof window === 'undefined' ? undefined : window.Telegram)?.WebApp.initDataUnsafe?.user
    ?.language_code === 'en-US'
    ? 'lb'
    : 'kg';
}

let unit: WeightUnit = initialUnit();

export const getUnit = (): WeightUnit => unit;

export function setUnit(next: WeightUnit): void {
  window.localStorage.setItem(STORAGE_KEY, next);
  unit = next;
  window.location.reload();
}

/** A weight in kilograms as the number to show. Pounds go to a tenth. */
export function toDisplay(kg: number): number {
  return unit === 'kg' ? kg : Math.round(kg * POUNDS_PER_KG * 10) / 10;
}

/** What the user typed, back to kilograms (two decimals are kept, like the server does). */
export function fromDisplay(value: number): number {
  return unit === 'kg' ? value : Math.round((value / POUNDS_PER_KG) * 100) / 100;
}
