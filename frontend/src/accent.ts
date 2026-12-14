import type { CoachSettings } from './api/client';

type Accent = NonNullable<CoachSettings['accent']>;

/** Blue repeats --accent of styles.css; the text on every one is --accent-text. */
export const ACCENTS: Record<Accent, string> = {
  blue: '#6cc4ff',
  orange: '#ff8a3d',
  violet: '#b9a2ff',
  pink: '#ff8fc7',
};

/** The cups for the best since a break can be switched off: CSS hides them. */
export function applyBlueCups(show: boolean | undefined): void {
  document.documentElement.dataset.blueCups = show === false ? 'off' : 'on';
}

export function applyAccent(accent: Accent | undefined): void {
  const { style } = document.documentElement;
  if (!accent || accent === 'blue') {
    style.removeProperty('--accent');
    style.removeProperty('--accent-soft');
    return;
  }
  style.setProperty('--accent', ACCENTS[accent]);
  // The same colour at 14% opacity.
  style.setProperty('--accent-soft', `${ACCENTS[accent]}24`);
}
