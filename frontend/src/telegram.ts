import { applyTheme } from './theme';

export function setUpTelegram(): void {
  const app = window.Telegram?.WebApp;
  if (!app) return;
  app.ready();
  const paint = () => applyTheme(app.themeParams ?? {});
  paint();
  app.onEvent?.('themeChanged', paint);
  app.expand();
  // A swipe down while scrolling a workout must not close the app.
  if (app.isVersionAtLeast('7.7')) app.disableVerticalSwipes();
  // Full screen is for phones; on a computer it would cover the whole monitor.
  const onPhone = app.platform === 'android' || app.platform === 'ios';
  if (onPhone && app.isVersionAtLeast('8.0')) {
    app.requestFullscreen();
  }
}

/** Telegram's own dialog inside Telegram, the browser one elsewhere. */
export function confirm(message: string): Promise<boolean> {
  const app = window.Telegram?.WebApp;
  if (app?.initData && app.isVersionAtLeast('6.2')) {
    return new Promise((resolve) => app.showConfirm(message, resolve));
  }
  return Promise.resolve(window.confirm(message));
}

export function haptic(kind: 'tap' | 'success'): void {
  const app = window.Telegram?.WebApp;
  if (!app?.initData || !app.isVersionAtLeast('6.1')) return;
  if (kind === 'success') app.HapticFeedback.notificationOccurred('success');
  else app.HapticFeedback.impactOccurred('light');
}
