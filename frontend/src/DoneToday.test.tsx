// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { DoneToday } from './screens/DoneToday';
import { WORKOUT } from './testData';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('shows how the finished workout went', async () => {
  const exercise = WORKOUT.exercises[0];
  const finished = {
    ...WORKOUT,
    day_name: 'Грудь',
    started_at: '2026-12-11T17:44:00Z',
    finished_at: '2026-12-11T19:49:00Z',
    exercises: [
      {
        ...exercise,
        sets: [
          {
            id: 1,
            type: 'work',
            weight: 40,
            reps: 10,
            reps_in_reserve: null,
            note: null,
            record: null,
          },
          {
            id: 2,
            type: 'work',
            weight: 42.5,
            reps: 8,
            reps_in_reserve: null,
            note: null,
            record: { color: 'gold', kinds: ['weight'], form_returned: false },
          },
          {
            id: 3,
            type: 'failure',
            weight: 40,
            reps: 6,
            reps_in_reserve: null,
            note: 'болит плечо на левой руке, сделал только на правую',
            record: null,
          },
        ],
      },
    ],
  };
  vi.stubGlobal(
    'fetch',
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(finished), { status: 200 }))),
  );

  render(<DoneToday id={11} />);

  expect(await screen.findByText('Тренировка сегодня сделана')).toBeTruthy();
  screen.getByRole('heading', { name: 'Грудь' });
  // The length, the exercises and the sets, each with its number.
  expect(screen.getByText('125').nextSibling?.textContent).toBe('Минут');
  expect(screen.getByText('Подходов').previousSibling?.textContent).toBe('3');
  screen.getByText('Рекорды');
  // Every set is a row of its own: its number or letter, then what was done and what was left.
  const rows = [...document.querySelectorAll('.done-sets li')].map((row) => row.textContent);
  expect(rows).toEqual(['140 кг × 10', '242,5 кг × 8', 'О40 кг × 6отказ']);
  // The note is an icon in the row and opens with a tap.
  fireEvent.click(screen.getByRole('button', { name: 'Заметка к подходу' }));
  screen.getByText('болит плечо на левой руке, сделал только на правую');
});

test('names what was skipped on purpose and does not ask why again', async () => {
  const finished = {
    ...WORKOUT,
    exercises: [],
    removed: [{ exercise_id: 9, name: 'Подъём штанги на бицепс', reason: null }],
  };
  vi.stubGlobal(
    'fetch',
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(finished), { status: 200 }))),
  );

  render(<DoneToday id={11} />);

  expect(await screen.findByText('Пропущено')).toBeTruthy();
  screen.getByText('Подъём штанги на бицепс');
  expect(screen.queryByText('Что помешало?')).toBeNull();
});

test('a workout with more repetitions than the last time says so, a worse one says nothing', async () => {
  const exercise = WORKOUT.exercises[0];
  const set = (id: number, reps: number) => ({
    id,
    type: 'work',
    weight: 60,
    reps,
    reps_in_reserve: null,
    note: null,
    record: null,
  });
  const last = { workout_id: 5, performed_on: '2026-12-08', sets: [set(7, 10), set(8, 9)] };
  const serve = (sets: ReturnType<typeof set>[]) =>
    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        Promise.resolve(
          new Response(
            JSON.stringify({ ...WORKOUT, exercises: [{ ...exercise, sets, recent: [last] }] }),
          ),
        ),
      ),
    );

  serve([set(1, 11), set(2, 9)]);
  render(<DoneToday id={11} />);
  await screen.findByText('Молодец! Всего 20 повторений, на 1 больше, чем в прошлый раз.');
  cleanup();

  serve([set(1, 9), set(2, 9)]);
  render(<DoneToday id={11} />);
  await screen.findByRole('heading', { name: WORKOUT.exercises[0].name });
  expect(screen.queryByText(/больше, чем в прошлый раз/)).toBeNull();
});
