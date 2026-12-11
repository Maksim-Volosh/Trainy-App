// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { Home } from './Home';
import { TODAY } from './testData';

const CURL = {
  id: 7,
  name: 'Подъём штанги на бицепс',
  primary_muscles: ['biceps'],
  equipment: 'barbell',
  is_custom: false,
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
  render(<Home user={{ first_name: 'Макс' }} />);
  fireEvent.click(screen.getByRole('button', { name: 'Программы' }));
  fireEvent.click(await screen.findByText('Новая программа', { selector: 'button' }));
  fireEvent.change(await screen.findByLabelText('Название'), { target: { value: 'Фулбади' } });
}

test('builds a day with an exercise and saves it twice without duplicating', async () => {
  await openNewProgram();
  fireEvent.click(screen.getByText('Добавить день'));
  fireEvent.click(screen.getByText('Добавить упражнение'));
  fireEvent.click(await screen.findByText(CURL.name));
  fireEvent.change(screen.getByLabelText('Схема'), { target: { value: 'pyramid' } });

  fireEvent.click(screen.getByText('Сохранить'));
  expect(await screen.findByText('Сохранено')).toBeTruthy();
  // Saving also refreshes the program list, so look at the last write.
  const written = () => requests.filter((r) => r.method !== 'GET').at(-1);
  expect(written()).toEqual({
    method: 'POST',
    url: '/api/programs',
    body: {
      name: 'Фулбади',
      schedule: 'rotation',
      defaults: { scheme: 'pyramid', progression: 'reps', sets: 3, reps_low: 6, reps_high: 10 },
      days: [
        {
          id: null,
          name: 'День 1',
          weekdays: [],
          exercises: [
            {
              exercise_id: 7,
              scheme: 'pyramid',
              sets: 3,
              reps_low: 6,
              reps_high: 10,
              rest_seconds: null,
              progression: 'reps',
              custom: false,
              priority: null,
              superset_group: null,
            },
          ],
        },
      ],
    },
  });

  fireEvent.change(screen.getByLabelText('Название'), { target: { value: 'Фулбади 2' } });
  fireEvent.click(screen.getByText('Сохранить'));
  await screen.findByText('Сохранено');
  const last = written();
  expect(last).toMatchObject({ method: 'PUT', url: '/api/programs/5' });
  expect(last?.body).toMatchObject({ days: [{ id: 1 }] });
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
  expect(screen.getByLabelText('Название')).toBeTruthy();
});

test('shows a program to read and sets up one exercise alone', async () => {
  const target = { scheme: 'straight', progression: 'reps', sets: 3, reps_low: 8, reps_high: 12 };
  const program = {
    id: 5,
    name: 'Фулбади',
    schedule: 'rotation',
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
  render(<Home user={{ first_name: 'Макс' }} />);
  fireEvent.click(screen.getByRole('button', { name: 'Программы' }));
  fireEvent.click(await screen.findByText('Фулбади'));

  const row = await screen.findByRole('button', { name: /Подъём штанги на бицепс/ });
  expect(screen.queryByLabelText('Название')).toBeNull();
  expect(screen.queryByLabelText('Подходы')).toBeNull();
  fireEvent.click(row);
  fireEvent.click(screen.getByLabelText('Свои настройки'));
  fireEvent.change(screen.getByLabelText('Подходы'), { target: { value: '5' } });
  fireEvent.click(screen.getByText('Сохранить'));

  await vi.waitFor(() => expect(requests.at(-1)?.method).toBe('PUT'));
  expect(requests.at(-1)?.body).toMatchObject({
    days: [{ id: 1, exercises: [{ exercise_id: 7, sets: 5, custom: true }] }],
  });
});
