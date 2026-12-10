/**
 * Custom Telegram themes can give colours that cannot be read: dim text, an accent
 * that fades into the background, cards of the same colour as the page. Each colour of
 * the theme is kept only if it is visible enough, otherwise ours replaces it.
 */

export interface ThemeColors {
  bg_color?: string;
  text_color?: string;
  hint_color?: string;
  button_color?: string;
  button_text_color?: string;
  secondary_bg_color?: string;
}

const OURS = {
  dark: { bg: '#111111', text: '#f2f2f2', hint: '#9b9b9b', accent: '#3d93d6', surface: '#222222' },
  light: { bg: '#ffffff', text: '#111111', hint: '#6d6d6d', accent: '#2078bd', surface: '#f0f0f0' },
};

/** WCAG relative luminance of #rrggbb. */
function luminance(color: string): number {
  const [r, g, b] = [1, 3, 5].map((start) => {
    const value = parseInt(color.slice(start, start + 2), 16) / 255;
    return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrast(first: string, second: string): number {
  const [low, high] = [luminance(first), luminance(second)].sort((a, b) => a - b);
  return (high + 0.05) / (low + 0.05);
}

/** The values of our CSS variables for a theme. */
export function readableColors(theme: ThemeColors): Record<string, string> {
  const given = theme.bg_color;
  const dark = given !== undefined && luminance(given) < 0.2;
  const ours = OURS[dark ? 'dark' : 'light'];
  const bg = given ?? ours.bg;
  const keep = (color: string | undefined, fallback: string, enough: (c: number) => boolean) =>
    color !== undefined && enough(contrast(color, bg)) ? color : fallback;

  const text = keep(theme.text_color, ours.text, (c) => c >= 7);
  // A hint must be readable, but quieter than the text.
  const hint = keep(theme.hint_color, ours.hint, (c) => c >= 3 && c < contrast(text, bg));
  const accent = keep(theme.button_color, ours.accent, (c) => c >= 3);
  const onAccent = theme.button_text_color;
  const accentText =
    onAccent !== undefined && contrast(onAccent, accent) >= 3
      ? onAccent
      : contrast('#ffffff', accent) >= contrast('#111111', accent)
        ? '#ffffff'
        : '#111111';
  const surface = keep(theme.secondary_bg_color, ours.surface, (c) => c >= 1.1);

  return {
    '--bg': bg,
    '--text': text,
    '--hint': hint,
    '--accent': accent,
    '--accent-text': accentText,
    '--surface': surface,
  };
}

export function applyTheme(theme: ThemeColors): void {
  // Native controls (lists, scrollbars) must follow the app, not the phone.
  const { '--bg': bg } = readableColors(theme);
  document.documentElement.style.colorScheme = luminance(bg) < 0.2 ? 'dark' : 'light';
  for (const [name, value] of Object.entries(readableColors(theme))) {
    document.documentElement.style.setProperty(name, value);
  }
}
