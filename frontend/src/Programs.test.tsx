// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { Home } from './Home';
import { TODAY } from './testData';

const CURL = {
  id: 7,
  name: 'Подъём штанги на бицепс',
  primary_muscles: ['biceps'],
  equipment: 'barbell',
  is_custom: false,
  is_compound: false,
  is_done: true,
  image: null,
};
const DEFAULTS = { sets: 3, reps: { low: 8, high: 12 }, heavy_reps: { low: 6, high: 10 } };
const requests: { method: string; url: string; body: unknown }[] = [];

beforeEach(() => {
  requests.length = 0;
  window.scrollTo = vi.fn();
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    const method = init.method ?? 'GET';
    const body = init.body && JSON.parse(init.body as string);
    requests.push({ method, url, body });
    const respond = (data: unknown) => Promise.resolve(new Response(JSON.stringify(data)));
    if (url === '/api/programs/defaults') return respond(DEFAULTS);
    if (url.startsWith('/api/today')) return respond(TODAY);
    if (url === '/api/workouts/current') return respond(null);
    if (url === '/api/rest/seen') return Promise.resolve(new Response(null, { status: 204 }));
    if (url.startsWith('/api/exercises?')) return respond([CURL]);
    if (method === 'GET') return respond([]);
    const days = body.days.map((day: { exercises: object[] }, index: number) => ({
      ...day,
      id: index + 1,
      exercises: day.exercises.map((item) => ({ ...item, name: CURL.name })),
    }));
    return respond({ ...body, id: 5, is_active: true, days });
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

async function openNewProgram() {
  render(
    <Home
      user={{ first_name: 'Макс', is_admin: false, consent_required: false, consent_version: 'x' }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Программы' }));
  fireEvent.click(await screen.findByText('+ Новая программа'));
  fireEvent.change(await screen.findByLabelText('Название'), { target: { value: 'Фулбади' } });
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Дальше'));
}

test('asks the name, then the sets, and ends on the first empty day', async () => {
  const back: (() => void)[] = [];
  vi.stubGlobal('Telegram', {
    WebApp: {
      initData: '',
      BackButton: {
        onClick: (handler: () => void) => back.push(handler),
        offClick: vi.fn(),
        show: vi.fn(),
        hide: vi.fn(),
      },
    },
  });
  render(
    <Home
      user={{ first_name: 'Макс', is_admin: false, consent_required: false, consent_version: 'x' }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Программы' }));
  fireEvent.click(await screen.findByText('+ Новая программа'));

  const next = await screen.findByText('Дальше');
  expect((next as HTMLButtonElement).disabled).toBe(true);
  fireEvent.change(screen.getByLabelText('Название'), { target: { value: 'Фулбади' } });
  fireEvent.click(next);

  // Sets, repetitions and when to add weight; no scheme and no order of days.
  expect(screen.getByLabelText('Когда прибавлять вес')).toBeTruthy();
  expect(screen.queryByLabelText('Схема')).toBeNull();
  expect(screen.queryByText('Порядок дней')).toBeNull();
  // Telegram's back button leads one step back, to the name.
  back.at(-1)!();
  expect(await screen.findByLabelText('Название')).toBeTruthy();
  fireEvent.click(screen.getByText('Дальше'));
  fireEvent.click(screen.getByText('Дальше'));

  expect(screen.getByRole('heading', { name: 'Фулбади' })).toBeTruthy();
  // The first day is there at once, empty.
  expect(screen.getAllByLabelText('Название дня')).toHaveLength(1);
  expect(screen.queryByLabelText('Название')).toBeNull();
});

test('builds a day with an exercise, saves it and leaves the editor', async () => {
  await openNewProgram();
  fireEvent.click(screen.getByText('Добавить упражнение'));
  fireEvent.click(await screen.findByText(CURL.name));
  // The name and the sets were asked before: they are not on the screen again.
  expect(screen.queryByLabelText('Название')).toBeNull();
  expect(screen.queryByLabelText('Схема')).toBeNull();

  fireEvent.click(screen.getByText('Сохранить'));
  // The editor is left once the program is stored.
  await vi.waitFor(() => expect(screen.queryByLabelText('Название')).toBeNull());
  // Saving also refreshes the program list, so look at the last write.
  const written = () => requests.filter((r) => r.method !== 'GET').at(-1);
  expect(written()).toEqual({
    method: 'POST',
    url: '/api/programs',
    body: {
      name: 'Фулбади',
      schedule: 'weekdays',
      defaults: { scheme: 'straight', progression: 'reps', sets: 3, reps_low: 8, reps_high: 12 },
      days: [
        {
          id: null,
          name: 'День 1',
          weekdays: [1],
          exercises: [
            {
              exercise_id: 7,
              scheme: 'straight',
              sets: 3,
              reps_low: 8,
              reps_high: 12,
              rest_seconds: null,
              progression: 'reps',
              custom: false,
              priority: null,
              superset_group: null,
              warmup: null,
            },
          ],
        },
      ],
    },
  });
});

test('a day has one weekday, and copying or removing it is in its menu', async () => {
  await openNewProgram();
  expect(screen.queryByRole('button', { name: 'Копия' })).toBeNull();

  const monday = screen.getByRole('button', { name: 'Пн' });
  expect(monday.getAttribute('aria-pressed')).toBe('true');
  fireEvent.click(screen.getByRole('button', { name: 'Ср' }));
  // Choosing another weekday replaces the first one.
  expect(monday.getAttribute('aria-pressed')).toBe('false');
  expect(screen.getByRole('button', { name: 'Ср' }).getAttribute('aria-pressed')).toBe('true');

  fireEvent.click(screen.getByRole('button', { name: 'Действия с днём' }));
  fireEvent.click(screen.getByText('Сделать копию'));
  expect(screen.getAllByLabelText('Название дня')).toHaveLength(2);

  fireEvent.click(screen.getAllByRole('button', { name: 'Действия с днём' })[1]);
  fireEvent.click(screen.getByText('Убрать день'));
  await vi.waitFor(() => expect(screen.getAllByLabelText('Название дня')).toHaveLength(1));
});

test('an exercise card has the numbers and the rest, and the rarer things in its menu', async () => {
  await openNewProgram();
  fireEvent.click(screen.getByText('Добавить упражнение'));
  fireEvent.click(await screen.findByText(CURL.name));

  // No own-settings box, no scheme and no hints on the card itself.
  expect(screen.queryByText('Свои настройки')).toBeNull();
  expect(screen.queryByLabelText('Схема')).toBeNull();
  fireEvent.change(screen.getByLabelText('Подходы'), { target: { value: '5' } });

  fireEvent.click(screen.getByRole('button', { name: 'Настройки упражнения' }));
  fireEvent.change(screen.getByLabelText('Схема'), { target: { value: 'pyramid' } });
  fireEvent.click(screen.getByLabelText('Главное: не убирать, когда мало времени'));
  fireEvent.click(screen.getByText('Убрать упражнение'));
  await vi.waitFor(() => expect(screen.queryByText(CURL.name)).toBeNull());
});

test('asks before leaving unsaved changes', async () => {
  const back: (() => void)[] = [];
  vi.stubGlobal('Telegram', {
    WebApp: {
      initData: '',
      BackButton: {
        onClick: (handler: () => void) => back.push(handler),
        offClick: vi.fn(),
        show: vi.fn(),
        hide: vi.fn(),
      },
    },
  });
  const ask = vi.spyOn(window, 'confirm').mockReturnValue(false);
  await openNewProgram();

  back.at(-1)!();

  await vi.waitFor(() => expect(ask).toHaveBeenCalled());
  expect(screen.getByRole('heading', { name: 'Фулбади' })).toBeTruthy();
});

test('shows a program to read and opens the card of an exercise', async () => {
  const target = { scheme: 'straight', progression: 'reps', sets: 3, reps_low: 8, reps_high: 12 };
  const program = {
    id: 5,
    name: 'Фулбади',
    schedule: 'rotation',
    adjustments: [],
    is_active: true,
    defaults: target,
    days: [
      {
        id: 1,
        name: 'День 1',
        weekdays: [],
        exercises: [
          { ...target, exercise_id: 7, name: CURL.name, rest_seconds: null, custom: false },
        ],
      },
    ],
  };
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    const method = init.method ?? 'GET';
    const body = init.body && JSON.parse(init.body as string);
    requests.push({ method, url, body });
    const respond = (data: unknown) => Promise.resolve(new Response(JSON.stringify(data)));
    if (url === '/api/programs/defaults') return respond(DEFAULTS);
    if (url === '/api/programs/5') return respond(program);
    if (url === '/api/programs')
      return respond([{ id: 5, name: 'Фулбади', is_active: true, days: 1 }]);
    if (url.startsWith('/api/today')) return respond(TODAY);
    return respond(null);
  });
  render(
    <Home
      user={{ first_name: 'Макс', is_admin: false, consent_required: false, consent_version: 'x' }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Программы' }));
  fireEvent.click(await screen.findByText('Фулбади'));

  const row = await screen.findByRole('button', { name: /Подъём штанги на бицепс/ });
  expect(screen.queryByLabelText('Название')).toBeNull();
  expect(screen.queryByLabelText('Подходы')).toBeNull();
  fireEvent.click(row);

  // The card of the exercise opens; the program is not touched.
  await vi.waitFor(() => expect(requests.at(-1)?.url).toContain('/api/exercises/7'));
  expect(requests.some((r) => r.method === 'PUT')).toBe(false);
});

test('the days are put in another order in a list of their own, without the exercises', async () => {
  await openNewProgram();
  // With one day there is nothing to reorder.
  fireEvent.click(screen.getByRole('button', { name: 'Действия с днём' }));
  expect(screen.queryByText('Поменять дни местами')).toBeNull();
  fireEvent.click(screen.getByText('Сделать копию'));
  fireEvent.click(screen.getAllByRole('button', { name: 'Действия с днём' })[0]);
  fireEvent.click(screen.getByText('Поменять дни местами'));

  const sheet = screen.getByRole('dialog');
  expect(within(sheet).getByText('Порядок дней')).toBeTruthy();
  expect(sheet.querySelectorAll('.day-order')).toHaveLength(2);
});
