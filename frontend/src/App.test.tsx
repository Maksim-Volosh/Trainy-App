// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { App } from './App';
import { TODAY } from './testData';

function respond(status: number, body: object = {}, onboarded = true) {
  const answer = (url: string) => {
    if (status === 200 && url === '/api/profile') return { onboarded, exercises_with_history: 0 };
    if (url.startsWith('/api/today')) return TODAY;
    if (url === '/api/workouts/current') return null;
    return body;
  };
  const fetch = vi.fn((url: string, init: RequestInit) => {
    if (init.method !== 'GET') return Promise.resolve(new Response(null, { status: 204 }));
    return Promise.resolve(new Response(JSON.stringify(answer(url)), { status }));
  });
  vi.stubGlobal('fetch', fetch);
  return fetch;
}

beforeEach(() => {
  window.scrollTo = vi.fn();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('greets a user from the whitelist', async () => {
  respond(200, { first_name: 'Макс' });
  render(<App />);
  expect(await screen.findByText('Привет, Макс')).toBeTruthy();
});

test('tells a stranger that the app opens soon', async () => {
  respond(403);
  render(<App />);
  expect(await screen.findByText('Trainy скоро откроется')).toBeTruthy();
});

test('asks to open from the bot without valid init data', async () => {
  respond(401);
  render(<App />);
  expect(await screen.findByText('Открой Trainy из бота')).toBeTruthy();
});

test('lets the user retry after a server error', async () => {
  respond(500);
  render(<App />);
  const retry = await screen.findByText('Повторить');
  respond(200, { first_name: 'Макс' });
  fireEvent.click(retry);
  expect(await screen.findByText('Привет, Макс')).toBeTruthy();
});

test('walks a new user through the questionnaire, any step of which can be skipped', async () => {
  const fetch = respond(200, { first_name: 'Макс' }, false);
  render(<App />);
  fireEvent.click(await screen.findByText('Начать'));
  // The experience slider: its third step.
  fireEvent.change(screen.getByLabelText('Опыт'), { target: { value: '2' } });
  fireEvent.click(screen.getByText('Дальше'));
  for (let step = 0; step < 3; step += 1) fireEvent.click(screen.getByText('Пропустить'));
  fireEvent.click(screen.getByText('Нет, начну с нуля'));
  fireEvent.click(screen.getByText('Пока без программы'));
  fireEvent.click(screen.getByText('Перейти в Trainy'));

  expect(await screen.findByText('Привет, Макс')).toBeTruthy();
  const saved = fetch.mock.calls.find(([, init]) => init.method === 'PUT')!;
  expect(JSON.parse(saved[1].body as string)).toMatchObject({
    experience: 'one_to_three',
    onboarded: true,
  });
});

test('points at one thing at a time and remembers what was seen', async () => {
  // jsdom has no layout: pretend that everything marked is on screen.
  Element.prototype.getClientRects = () => [{}] as unknown as DOMRectList;
  const fetch = respond(200, { first_name: 'Макс' });
  fetch.mockImplementation((url: string, init: RequestInit) => {
    if (init.method !== 'GET') return Promise.resolve(new Response(null, { status: 204 }));
    const body =
      url === '/api/profile'
        ? { onboarded: true, hints_seen: [], exercises_with_history: 0 }
        : url.startsWith('/api/today')
          ? TODAY
          : url === '/api/workouts/current'
            ? null
            : url === '/api/programs'
              ? []
              : { first_name: 'Макс' };
    return Promise.resolve(new Response(JSON.stringify(body)));
  });
  render(<App />);

  expect(await screen.findByText(/Начнём с программы/)).toBeTruthy();
  // Doing what it says counts as seen, and the next screen has its own hint.
  fireEvent.click(screen.getByText('Создать программу'));
  expect(await screen.findByText('Нажми и собери свою: дни, упражнения, подходы.')).toBeTruthy();

  await vi.waitFor(() => {
    const saved = fetch.mock.calls.find(([, init]) => init.method === 'PUT');
    expect(JSON.parse(saved![1].body as string)).toMatchObject({
      hints_seen: ['create-program'],
    });
  });
  fireEvent.click(screen.getByText('Выключить подсказки'));
  await vi.waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
});
