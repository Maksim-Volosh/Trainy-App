// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import type { Profile } from './api/client';
import { Onboarding } from './screens/Onboarding';

vi.mock('./api/client', async (importOriginal) => ({
  ...(await importOriginal<typeof import('./api/client')>()),
  getCoachSettings: () => Promise.resolve(null),
}));

const profile = { onboarded: false } as Profile;

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  vi.stubGlobal('matchMedia', () => ({ matches: true }));
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('the welcome has one button and no way to skip', () => {
  render(<Onboarding profile={profile} onDone={() => undefined} />);
  expect(screen.getByRole('heading', { name: /Trainy\s+—\s+дневник и тренер/ })).toBeTruthy();
  expect(screen.getByText('Начать')).toBeTruthy();
  expect(screen.queryByText(/Пропустить/)).toBeNull();
});

test('five scenes lead to the questions, and the scenes can be paged back', () => {
  render(<Onboarding profile={profile} onDone={() => undefined} />);
  fireEvent.click(screen.getByText('Начать'));
  // Every scene is in the page; only the one on view is open to focus and to a reader.
  const open = () =>
    [...document.querySelectorAll('.slide')].map((slide) => !slide.hasAttribute('inert'));
  expect(open()).toEqual([true, false, false, false, false]);

  fireEvent.click(screen.getByText('Дальше'));
  expect(open()).toEqual([false, true, false, false, false]);
  fireEvent.keyDown(window, { key: 'ArrowLeft' });
  expect(open()).toEqual([true, false, false, false, false]);

  for (let step = 0; step < 4; step += 1)
    fireEvent.click(screen.getByText(/^Дальше$|^Познакомимся$/));
  expect(open()).toEqual([false, false, false, false, true]);

  fireEvent.click(screen.getByText('Познакомимся'));
  // The questions begin, with the trainer asking.
  expect(screen.getByRole('heading', { name: 'Поехали! Как давно ты в зале?' })).toBeTruthy();
});

test('the tour can be skipped from the first scene', () => {
  render(<Onboarding profile={profile} onDone={() => undefined} />);
  fireEvent.click(screen.getByText('Начать'));
  fireEvent.click(screen.getByText('Пропустить'));
  expect(screen.getByRole('heading', { name: 'Поехали! Как давно ты в зале?' })).toBeTruthy();
});
