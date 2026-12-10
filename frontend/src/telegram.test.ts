// @vitest-environment jsdom
import { expect, test, vi } from 'vitest';

import { setUpTelegram } from './telegram';

function openOn(platform: string, supported = true) {
  const requestFullscreen = vi.fn();
  vi.stubGlobal('Telegram', {
    WebApp: {
      platform,
      ready: vi.fn(),
      disableVerticalSwipes: vi.fn(),
      expand: vi.fn(),
      isVersionAtLeast: () => supported,
      requestFullscreen,
      setHeaderColor: vi.fn(),
      setBackgroundColor: vi.fn(),
    },
  });
  setUpTelegram();
  return requestFullscreen;
}

test('goes full screen on a phone only', () => {
  expect(openOn('android')).toHaveBeenCalled();
  expect(openOn('tdesktop')).not.toHaveBeenCalled();
  expect(openOn('ios', false)).not.toHaveBeenCalled();
});
