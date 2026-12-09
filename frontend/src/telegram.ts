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
