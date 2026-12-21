// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { StartPathCard } from './StartPathCard';

const STEPS = ['hello', 'profile', 'program', 'first_workout', 'review'].map((id, i) => ({
  id,
  state: i === 0 ? 'done' : i === 1 ? 'next' : 'ahead',
  milestone: i < 3 ? 'base' : i < 4 ? 'training' : 'review',
}));

function path(extra: object = {}) {
  return {
    steps: STEPS,
    done: 1,
    total: 5,
    next_id: 'profile',
    milestones_done: [],
    news: [],
    celebrate: null,
    intro: false,
    finished: false,
    own_workouts: 0,
    workouts_to_review: 6,
    ...extra,
  };
}

function serve(body: object | null) {
  const fetch = vi.fn((url: string, init?: RequestInit) => {
    const get = !init?.method || init.method === 'GET';
    if (!get) return Promise.resolve(new Response(null, { status: 204 }));
    return Promise.resolve(
      new Response(JSON.stringify(url.startsWith('/api/me/path') ? body : {})),
    );
  });
  vi.stubGlobal('fetch', fetch);
  return fetch;
}

beforeEach(() => {
  localStorage.setItem('trainy.language', 'ru');
  localStorage.setItem('trainy.language.chosen', '1');
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('shows how far the first review is and one hint with the button', async () => {
  serve(path({ workouts_to_review: 4 }));
  render(<StartPathCard version={0} />);
  expect(await screen.findByText('2 из 6')).toBeTruthy();
  expect(screen.getByText('Осталось тренировок: 4')).toBeTruthy();
});

test('draws nothing when the server has no path', async () => {
  const fetch = serve(null);
  const { container } = render(<StartPathCard version={0} />);
  await vi.waitFor(() => expect(fetch).toHaveBeenCalled());
  expect(container.querySelector('.path')).toBeNull();
});

test('a finished path says the review is ready and can be hidden', async () => {
  const fetch = serve(path({ finished: true, workouts_to_review: 0 }));
  render(<StartPathCard version={0} />);
  expect(await screen.findByText('6 из 6')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Скрыть путь' }));
  await vi.waitFor(() =>
    expect(fetch.mock.calls.some(([url]) => url === '/api/me/path/hide')).toBe(true),
  );
});
