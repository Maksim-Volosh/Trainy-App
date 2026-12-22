// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { App } from './App';
import { today } from './format';
import { TODAY, WORKOUT } from './testData';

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
  localStorage.clear();
  localStorage.setItem('trainy.language', 'ru');
  localStorage.setItem('trainy.language.chosen', '1');
  window.scrollTo = vi.fn();
  vi.stubGlobal('matchMedia', () => ({ matches: true }));
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('greets a user from the whitelist', async () => {
  respond(200, { first_name: 'Макс', is_admin: false });
  render(<App />);
  expect(await screen.findByText('Привет, Макс')).toBeTruthy();
});

test('shows the result of a workout finished today with a button for a clean one', async () => {
  const fetch = respond(200, { first_name: 'Макс', is_admin: false });
  const usual = fetch.getMockImplementation()!;
  fetch.mockImplementation((url: string, init: RequestInit) => {
    if (url.startsWith('/api/today')) {
      return Promise.resolve(
        new Response(
          JSON.stringify({
            ...TODAY,
            done_today: 11,
            days: [
              { id: 1, name: 'Грудь', planned: null },
              { id: 2, name: 'Спина', planned: null },
            ],
          }),
          { status: 200 },
        ),
      );
    }
    if (url === '/api/workouts/11') {
      const finished = {
        ...WORKOUT,
        performed_on: today(),
        finished_at: '2026-12-10T11:00:00Z',
        day_name: 'Грудь',
      };
      return Promise.resolve(new Response(JSON.stringify(finished), { status: 200 }));
    }
    return usual(url, init);
  });
  render(<App />);

  expect(await screen.findByText('Тренировка сегодня сделана')).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Начать чистую тренировку' })).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Начать' })).toBeNull();
  expect(screen.getByRole('button', { name: 'Поделиться в сторис' })).toBeTruthy();
  fireEvent.click(screen.getByText('Другой день'));
  expect(screen.getByRole('button', { name: 'Спина' })).toBeTruthy();
});

test('tells a stranger to ask the bot for access', async () => {
  respond(403);
  render(<App />);
  expect(await screen.findByText('Нужен доступ')).toBeTruthy();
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
  respond(200, { first_name: 'Макс', is_admin: false });
  fireEvent.click(retry);
  expect(await screen.findByText('Привет, Макс')).toBeTruthy();
});

test('walks a beginner from the questions to a ready program', async () => {
  const coach = { cautions: [], seen_whats_new: false, first_weight_help: null };
  const preview = {
    name: 'Всё тело, 3 дня',
    adjustments: [],
    days: ['День А', 'День Б'].map((name) => ({
      name,
      minutes: 45,
      exercises: [{ exercise_id: 1, name: `Упражнение ${name}`, sets: 3 }],
    })),
  };
  const fetch = respond(200, { first_name: 'Макс', is_admin: false }, false);
  const usual = fetch.getMockImplementation()!;
  fetch.mockImplementation((url: string, init: RequestInit) => {
    const body =
      url === '/api/coach-settings' && init.method === 'GET'
        ? coach
        : url === '/api/templates/preview'
          ? preview
          : url === '/api/programs' || url.startsWith('/api/templates/catalog')
            ? []
            : url === '/api/programs/from-template'
              ? {}
              : null;
    return body ? Promise.resolve(new Response(JSON.stringify(body))) : usual(url, init);
  });
  render(<App />);
  fireEvent.click(await screen.findByText('Начать'));
  // Four scenes first, then the questions.
  for (let scene = 0; scene < 3; scene += 1) fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Познакомимся'));
  expect(screen.getByText('Шаг 1 из 7')).toBeTruthy();
  fireEvent.click(screen.getByText('Только начинаю'));
  // Under the answer: what it changes.
  expect(screen.getByText(/Стартуем с лёгких весов и прибавляем каждую тренировку/)).toBeTruthy();
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Держать форму'));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByRole('button', { name: '3' }));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('45 мин'));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Плечо'));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('15 кг'));
  fireEvent.click(screen.getByText('Дальше'));

  expect(await screen.findByText(/Есть история в FitNotes/)).toBeTruthy();
  fireEvent.click(await screen.findByText('Показать все дни'));
  expect(screen.getByText('Упражнение День Б')).toBeTruthy();
  // The panel has its own button to take the program, after the one of the page.
  fireEvent.click(screen.getAllByText('Взять эту программу').at(-1)!);
  expect(await screen.findByText(/Первая тренировка: День А. Начнём с лёгких весов/)).toBeTruthy();
  fireEvent.click(screen.getByText('На главную'));

  expect(await screen.findByText('Привет, Макс')).toBeTruthy();
  const bodies = (url: string) =>
    fetch.mock.calls
      .filter(([called, init]) => called === url && init.method === 'PUT')
      .map(([, init]) => JSON.parse(init.body as string) as object);
  expect(bodies('/api/profile').at(-1)).toMatchObject({
    experience: 'beginner',
    onboarded: true,
  });
  expect(bodies('/api/coach-settings')).toMatchObject([
    { cautions: ['shoulder'], bar_weight: 15 },
    { seen_whats_new: true },
  ]);
});

test('asks only an experienced user about other apps and then offers the questionnaire program', async () => {
  const coach = { cautions: [], seen_whats_new: false, first_weight_help: null };
  const preview = {
    name: 'Full Body, 3 дня',
    adjustments: [],
    days: [
      { name: 'День А', minutes: 45, exercises: [{ exercise_id: 1, name: 'Присед', sets: 3 }] },
    ],
  };
  const fetch = respond(200, { first_name: 'Макс', is_admin: false }, false);
  const usual = fetch.getMockImplementation()!;
  fetch.mockImplementation((url: string, init: RequestInit) => {
    const body =
      url === '/api/coach-settings' && init.method === 'GET'
        ? coach
        : url === '/api/templates/preview'
          ? preview
          : url === '/api/programs' || url.startsWith('/api/templates/catalog')
            ? []
            : null;
    return body ? Promise.resolve(new Response(JSON.stringify(body))) : usual(url, init);
  });
  render(<App />);
  fireEvent.click(await screen.findByText('Начать'));
  for (let scene = 0; scene < 3; scene += 1) fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Познакомимся'));
  fireEvent.click(screen.getByText('Занимаюсь 1–3 года'));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Держать форму'));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByRole('button', { name: '3' }));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('45 мин'));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Ничего'));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Дальше'));

  expect(await screen.findByText('Раньше записывал тренировки в другом приложении?')).toBeTruthy();
  fireEvent.click(screen.getByText('Нет, начну с нуля'));
  expect(await screen.findByText('Full Body, 3 дня')).toBeTruthy();
  expect(screen.queryByText(/Есть история в FitNotes/)).toBeNull();
});

test('comes back to the question where the app was closed, and goes back with the Telegram button', async () => {
  const coach = { cautions: [], seen_whats_new: false, first_weight_help: null };
  const preview = {
    name: 'Full Body, 3 дня',
    adjustments: [],
    days: [
      { name: 'День А', minutes: 45, exercises: [{ exercise_id: 1, name: 'Присед', sets: 3 }] },
    ],
  };
  const fetch = respond(200, { first_name: 'Макс', is_admin: false }, false);
  const usual = fetch.getMockImplementation()!;
  fetch.mockImplementation((url: string, init: RequestInit) => {
    const body =
      url === '/api/coach-settings' && init.method === 'GET'
        ? coach
        : url === '/api/templates/preview'
          ? preview
          : url === '/api/programs' || url.startsWith('/api/templates/catalog')
            ? []
            : null;
    return body ? Promise.resolve(new Response(JSON.stringify(body))) : usual(url, init);
  });
  const handlers = new Set<() => void>();
  window.Telegram = {
    WebApp: {
      BackButton: {
        onClick: (handler: () => void) => handlers.add(handler),
        offClick: (handler: () => void) => handlers.delete(handler),
        show: () => {},
        hide: () => {},
      },
    },
  } as never;
  render(<App />);
  fireEvent.click(await screen.findByText('Начать'));
  for (let scene = 0; scene < 3; scene += 1) fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Познакомимся'));
  fireEvent.click(screen.getByText('Занимаюсь 1–3 года'));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Держать форму'));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByRole('button', { name: '3' }));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('45 мин'));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Ничего'));
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Дальше'));

  expect(await screen.findByText('Раньше записывал тренировки в другом приложении?')).toBeTruthy();

  // The app is closed and opened again: the same question, with the way back.
  cleanup();
  render(<App />);
  expect(await screen.findByText('Раньше записывал тренировки в другом приложении?')).toBeTruthy();
  expect(screen.getByText('Шаг 7 из 7')).toBeTruthy();
  act(() => [...handlers].forEach((handler) => handler()));
  expect(await screen.findByText('Какой гриф в твоём зале?')).toBeTruthy();
  delete (window as { Telegram?: unknown }).Telegram;
});

test('points at one thing at a time and remembers what was seen', async () => {
  // jsdom has no layout: pretend that everything marked is on screen.
  Element.prototype.getClientRects = () => [{}] as unknown as DOMRectList;
  const fetch = respond(200, { first_name: 'Макс', is_admin: false });
  fetch.mockImplementation((url: string, init: RequestInit) => {
    if (init.method !== 'GET') return Promise.resolve(new Response(null, { status: 204 }));
    const body =
      url === '/api/profile'
        ? { onboarded: true, hints_seen: [], exercises_with_history: 0 }
        : url.startsWith('/api/today')
          ? TODAY
          : url === '/api/workouts/current'
            ? null
            : url === '/api/programs' || url.startsWith('/api/templates/catalog')
              ? []
              : { first_name: 'Макс', is_admin: false };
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

test('asks for the language once, on the first start, before anything is loaded', () => {
  localStorage.clear();
  const fetch = respond(200, { first_name: 'Макс', is_admin: false });
  render(<App />);
  expect(screen.getByRole('button', { name: 'Русский' })).toBeTruthy();
  expect(screen.getByRole('button', { name: 'English' })).toBeTruthy();
  expect(fetch).not.toHaveBeenCalled();
});

test('a language saved by an older version does not count: it is asked once more', () => {
  localStorage.clear();
  localStorage.setItem('trainy.language', 'ru');
  const fetch = respond(200, { first_name: 'Макс', is_admin: false });
  render(<App />);
  expect(screen.getByRole('button', { name: 'Русский' })).toBeTruthy();
  expect(fetch).not.toHaveBeenCalled();
});
