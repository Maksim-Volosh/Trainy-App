import { sendEvent } from './api/client';

/** Tells the server one simple thing happened (a name and a short detail); never fails loudly. */
export function track(name: string, detail?: string) {
  sendEvent(name, detail).catch(() => undefined);
}

const OPENED_KEY = 'trainy.opened';

/** Once per visit of the app, not on every screen. */
export function trackOpen() {
  if (sessionStorage.getItem(OPENED_KEY)) return;
  sessionStorage.setItem(OPENED_KEY, '1');
  track('app_open');
}
