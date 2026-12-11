// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { PlateauSheet } from './screens/Plateau';
import { TrendChart } from './screens/Trend';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const entry = { workout_id: null, performed_on: '2026-11-02', sets: [] };
const exercise = {
  id: 3,
  name: 'Жим штанги лёжа',
  is_compound: true,
  movement_type: 'push',
  primary_muscles: ['chest'],
  status_history: [entry, entry, entry, entry, entry],
};
const planned = {
  exercise_id: 3,
  name: 'Жим штанги лёжа',
  scheme: 'straight',
  sets: 3,
  reps_low: 8,
  reps_high: 12,
  progression: 'reps',
  rest_seconds: null,
  custom: false,
  priority: null,
  superset_group: null,
};
const program = {
  id: 1,
  name: 'Верх и низ',
  schedule: 'sequence',
  is_active: true,
  defaults: { scheme: 'straight', sets: 3, reps_low: 8, reps_high: 12, progression: 'reps' },
  days: [{ id: 2, name: 'Верх', weekdays: [], exercises: [planned] }],
};

function server() {
  const saved = vi.fn();
  vi.stubGlobal('fetch', (url: string, init?: RequestInit) => {
    if (init?.method === 'PUT') saved(JSON.parse(init.body as string));
    const body = url.includes('/programs/')
      ? program
      : url.endsWith('/programs')
        ? [{ id: 1, name: program.name, is_active: true, days: 1 }]
        : exercise;
    return Promise.resolve(new Response(JSON.stringify(body)));
  });
  vi.stubGlobal('confirm', () => true);
  return saved;
}

test('another range changes the exercise in the program and marks it as its own', async () => {
  const saved = server();
  const onClose = vi.fn();
  render(<PlateauSheet exerciseId={3} onClose={onClose} />);

  expect(await screen.findByText(/тренировок: 5/)).toBeTruthy();
  fireEvent.click(screen.getByText('Другой диапазон: 6–10'));
  await waitFor(() => expect(onClose).toHaveBeenCalled());
  expect(saved.mock.calls[0][0].days[0].exercises[0]).toMatchObject({
    reps_low: 6,
    reps_high: 10,
    sets: 3,
    custom: true,
  });
});

test('one more set', async () => {
  const saved = server();
  render(<PlateauSheet exerciseId={3} onClose={vi.fn()} />);

  fireEvent.click(await screen.findByText('Добавить подход: 3 → 4'));
  await waitFor(() => expect(saved).toHaveBeenCalled());
  expect(saved.mock.calls[0][0].days[0].exercises[0]).toMatchObject({ sets: 4, custom: true });
});

test('the trend says how much it grew', () => {
  const points = [100, 100, 104, 104].map((e1rm, i) => ({ date: `2026-11-0${i + 1}`, e1rm }));
  render(<TrendChart trend={{ points, change_percent: 4, weeks: 6 }} />);
  expect(screen.getByText('Расчётный максимум: +4 % за 6 нед.')).toBeTruthy();
  cleanup();
  render(<TrendChart trend={{ points, change_percent: 0, weeks: 6 }} />);
  expect(screen.getByText('Расчётный максимум не меняется 6 нед.')).toBeTruthy();
});
