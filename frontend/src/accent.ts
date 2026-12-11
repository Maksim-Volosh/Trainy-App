import type { CoachSettings } from './api/client';

type Accent = NonNullable<CoachSettings['accent']>;

/** Orange repeats --accent of styles.css; the text on every one is --accent-text. */
export const ACCENTS: Record<Accent, string> = {
  orange: '#ff8a3d',
  blue: '#6cc4ff',
  violet: '#b9a2ff',
  pink: '#ff8fc7',
};

export function applyAccent(accent: Accent | undefined): void {
  const { style } = document.documentElement;
  if (!accent || accent === 'orange') {
    style.removeProperty('--accent');
    style.removeProperty('--accent-soft');
    return;
  }
  style.setProperty('--accent', ACCENTS[accent]);
  // The same colour at 14% opacity.
  style.setProperty('--accent-soft', `${ACCENTS[accent]}24`);
}
