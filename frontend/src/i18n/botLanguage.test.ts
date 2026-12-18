// @vitest-environment jsdom
import { beforeEach, expect, test, vi } from 'vitest';

async function openWith(search: string, saved?: Record<string, string>) {
  localStorage.clear();
  for (const [key, value] of Object.entries(saved ?? {})) localStorage.setItem(key, value);
  window.history.replaceState(null, '', `/${search}`);
  vi.resetModules();
  return import('./index');
}

beforeEach(() => {
  localStorage.clear();
});

test('the language chosen in the bot is taken and not asked again', async () => {
  const i18n = await openWith('?lang=en');
  expect(i18n.getLanguage()).toBe('en');
  expect(i18n.hasChosenLanguage()).toBe(true);
});

test('without the bot and a choice the language is still asked', async () => {
  const i18n = await openWith('');
  expect(i18n.hasChosenLanguage()).toBe(false);
});

test('a language chosen here wins over an older button of the bot', async () => {
  const i18n = await openWith('?lang=en', {
    'trainy.language': 'ru',
    'trainy.language.chosen': '1',
  });
  expect(i18n.getLanguage()).toBe('ru');
});

test('a strange value in the address is ignored', async () => {
  const i18n = await openWith('?lang=de');
  expect(i18n.hasChosenLanguage()).toBe(false);
});
