export function setUpTelegram(): void {
  const app = window.Telegram?.WebApp;
  if (!app) return;
  app.ready();
  app.expand();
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
