/** The app has its own dark look; Telegram is only told to paint its frame to match.
 * The values repeat the tokens of styles.css (docs/design.md). */
const BACKGROUND = '#0e1014';

export function applyTheme(app: NonNullable<Window['Telegram']>['WebApp']): void {
  if (!app.isVersionAtLeast('6.1')) return;
  app.setHeaderColor(BACKGROUND);
  app.setBackgroundColor(BACKGROUND);
}
