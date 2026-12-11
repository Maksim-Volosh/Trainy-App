// @vitest-environment jsdom
import { afterEach, expect, test, vi } from 'vitest';

import { confirm } from './telegram';

afterEach(() => {
  vi.useRealTimers();
  delete (window as { Telegram?: unknown }).Telegram;
});

function install(showConfirm: (message: string, answer: (ok: boolean) => void) => void) {
  (window as unknown as { Telegram: unknown }).Telegram = {
    WebApp: { initData: 'x', isVersionAtLeast: () => true, showConfirm },
  };
}

test('a second dialog right after the first one waits and still gets its answer', async () => {
  vi.useFakeTimers();
  let open = false;
  install((_message, answer) => {
    if (open) throw new Error('WebAppPopupOpened');
    open = true;
    // The dialog is closed by the user, but Telegram frees it a moment later.
    answer(true);
    setTimeout(() => (open = false), 200);
  });

  const both = (async () => [await confirm('one'), await confirm('two')])();
  await vi.advanceTimersByTimeAsync(2000);

  expect(await both).toEqual([true, true]);
});

test('a dialog that cannot be shown counts as no instead of hanging', async () => {
  vi.useFakeTimers();
  install(() => {
    throw new Error('WebAppPopupOpened');
  });

  const answer = confirm('one');
  await vi.advanceTimersByTimeAsync(2000);

  expect(await answer).toBe(false);
});
