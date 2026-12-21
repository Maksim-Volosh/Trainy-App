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

const props = { version: 0, onPrograms: vi.fn(), onImport: vi.fn(), onBody: vi.fn() };

beforeEach(() => {
  localStorage.setItem('trainy.language', 'ru');
  localStorage.setItem('trainy.language.chosen', '1');
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('shows the count and the one next step, which opens the profile', async () => {
  serve(path());
  render(<StartPathCard {...props} />);
  expect(await screen.findByText('1 из 5')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Указать' }));
  expect(props.onBody).toHaveBeenCalled();
});

test('draws nothing when the server has no path', async () => {
  const fetch = serve(null);
  const { container } = render(<StartPathCard {...props} />);
  await vi.waitFor(() => expect(fetch).toHaveBeenCalled());
  expect(container.querySelector('.path')).toBeNull();
});

test('before the first workout it asks whether the working weight is known and saves the answer', async () => {
  const steps = STEPS.map((s, i) => ({ ...s, state: i < 3 ? 'done' : i === 3 ? 'next' : 'ahead' }));
  const fetch = vi.fn((url: string, init?: RequestInit) => {
    const get = !init?.method || init.method === 'GET';
    if (!get) return Promise.resolve(new Response(null, { status: 204 }));
    const body = url.startsWith('/api/me/path')
      ? path({ steps, next_id: 'first_workout', done: 3 })
      : { first_weight_help: null };
    return Promise.resolve(new Response(JSON.stringify(body)));
  });
  vi.stubGlobal('fetch', fetch);
  render(<StartPathCard {...props} />);
  fireEvent.click(await screen.findByRole('button', { name: 'Да, знаю' }));
  await vi.waitFor(() => {
    const put = fetch.mock.calls.find(
      ([url, init]) => url === '/api/coach-settings' && init?.method === 'PUT',
    );
    expect(JSON.parse(put?.[1]?.body as string).first_weight_help).toBe(false);
  });
});
