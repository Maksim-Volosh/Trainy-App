// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react';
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
            note: null,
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
  expect(rows).toEqual(['140 кг × 10', '242,5 кг × 8', 'М40 кг × 6ещё мог 0']);
});

test('names what was skipped and asks why', async () => {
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
  screen.getByText('Почему пропустил «Подъём штанги на бицепс»?');
  screen.getByRole('button', { name: 'Болею' });
});
