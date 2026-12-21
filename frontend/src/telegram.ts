import { applyTheme } from './theme';

export function setUpTelegram(): void {
  const app = window.Telegram?.WebApp;
  if (!app) return;
  app.ready();
  applyTheme(app);
  app.expand();
  // A swipe down while scrolling a workout must not close the app.
  if (app.isVersionAtLeast('7.7')) app.disableVerticalSwipes();
  // Full screen is for phones; on a computer it would cover the whole monitor.
  const onPhone = app.platform === 'android' || app.platform === 'ios';
  if (onPhone && app.isVersionAtLeast('8.0')) {
    app.requestFullscreen();
  }
}

// Telegram refuses a new dialog while the previous one is still closing.
const DIALOG_GAP_MS = 400;
let lastClosed = 0;
const pause = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

/** Telegram's own dialog inside Telegram, the browser one elsewhere. */
export async function confirm(message: string): Promise<boolean> {
  const app = window.Telegram?.WebApp;
  if (!(app?.initData && app.isVersionAtLeast('6.2'))) return window.confirm(message);
  const show = () =>
    new Promise<boolean>((resolve) =>
      app.showConfirm(message, (answer) => {
        lastClosed = Date.now();
        resolve(answer);
      }),
    );
  await pause(Math.max(0, lastClosed + DIALOG_GAP_MS - Date.now()));
  try {
    return await show();
  } catch {
    // Still busy: one more try after a pause; an unanswered dialog counts as «no».
    await pause(DIALOG_GAP_MS);
    return show().catch(() => false);
  }
}

export function haptic(kind: 'tap' | 'success'): void {
  const app = window.Telegram?.WebApp;
  if (!app?.initData || !app.isVersionAtLeast('6.1')) return;
  if (kind === 'success') app.HapticFeedback.notificationOccurred('success');
  else app.HapticFeedback.impactOccurred('light');
}

/** Whether the app can be put on the phone's home screen from here: not yet there, and Telegram can do it. */
export function canAddToHome(): Promise<boolean> {
  const app = window.Telegram?.WebApp;
  if (!(app?.initData && app.isVersionAtLeast('8.0'))) return Promise.resolve(false);
  return new Promise((resolve) => {
    try {
      app.checkHomeScreenStatus((status) => resolve(status === 'missed' || status === 'unknown'));
    } catch {
      resolve(false);
    }
  });
}

export function addToHome(): void {
  window.Telegram?.WebApp.addToHomeScreen();
}

/** Where the icon on the home screen of the phone stands: there, can be put, or not possible here. */
export function homeScreenState(): Promise<'added' | 'can' | 'unsupported'> {
  const app = window.Telegram?.WebApp;
  if (!(app?.initData && app.isVersionAtLeast('8.0'))) return Promise.resolve('unsupported');
  return new Promise((resolve) => {
    try {
      app.checkHomeScreenStatus((status) =>
        resolve(status === 'added' ? 'added' : status === 'unsupported' ? 'unsupported' : 'can'),
      );
    } catch {
      resolve('unsupported');
    }
  });
}

/** Calls back when the user has put the icon on the home screen; returns the way to stop. */
export function onHomeScreenAdded(callback: () => void): () => void {
  const app = window.Telegram?.WebApp;
  if (!app?.onEvent) return () => undefined;
  app.onEvent('homeScreenAdded', callback);
  return () => app.offEvent('homeScreenAdded', callback);
}
