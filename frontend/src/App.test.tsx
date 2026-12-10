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
  fireEvent.change(screen.getByLabelText('Опыт'), { target: { value: 'one_to_three' } });
  fireEvent.click(screen.getByText('Дальше'));
  for (let step = 0; step < 3; step += 1) fireEvent.click(screen.getByText('Пропустить'));
  fireEvent.click(screen.getByText('Нет, начну с нуля'));
  fireEvent.click(screen.getByText('Пока без программы'));
  fireEvent.click(screen.getByText('Перейти в Trainy'));

  fireEvent.click(await screen.findByText('Пропустить обучение'));
  expect(await screen.findByText('Привет, Макс')).toBeTruthy();
  const saved = fetch.mock.calls.find(([, init]) => init.method === 'PUT')!;
  expect(JSON.parse(saved[1].body as string)).toMatchObject({
    experience: 'one_to_three',
    onboarded: true,
  });
});

test('shows the tour once and remembers that it was seen', async () => {
  const fetch = respond(200, { first_name: 'Макс' });
  fetch.mockImplementation((url: string, init: RequestInit) => {
    if (init.method !== 'GET') return Promise.resolve(new Response(null, { status: 204 }));
    const body =
      url === '/api/profile'
        ? { onboarded: true, tour_seen: false, exercises_with_history: 0 }
        : url.startsWith('/api/today')
          ? TODAY
          : url === '/api/workouts/current'
            ? null
            : { first_name: 'Макс' };
    return Promise.resolve(new Response(JSON.stringify(body)));
  });
  render(<App />);

  expect(await screen.findByText('1 из 8')).toBeTruthy();
  fireEvent.click(screen.getByText('Дальше'));
  expect(screen.getByRole('heading', { name: 'Экран «Сегодня»' })).toBeTruthy();
  fireEvent.click(screen.getByText('Пропустить обучение'));

  expect(await screen.findByText('Привет, Макс')).toBeTruthy();
  await vi.waitFor(() => {
    const saved = fetch.mock.calls.find(([, init]) => init.method === 'PUT');
    expect(JSON.parse(saved![1].body as string)).toMatchObject({ tour_seen: true });
  });

  fireEvent.click(screen.getByRole('button', { name: 'Как пользоваться' }));
  expect(screen.getByRole('heading', { name: 'Как пользоваться' })).toBeTruthy();
});
