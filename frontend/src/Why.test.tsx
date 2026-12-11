// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { WhySheet } from './screens/Why';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const side = { date: '2026-11-02', weight: 60, reps: [8] };
const workout = {
  date: '2026-11-02',
  latest: false,
  reps_low: 8,
  sets: [
    { type: 'warmup', weight: 20, reps: 10, role: 'warmup' },
    { type: 'work', weight: 60, reps: 8, role: 'deciding' },
  ],
};
const why = {
  status: 'holding',
  grown_by: null,
  workouts: 3,
  before: side,
  after: { ...side, date: '2026-11-09' },
  estimate_before: 76,
  estimate_after: 76,
  compared: [workout, workout, { ...workout, date: '2026-11-09', latest: true }],
  goals: [
    { weight: 60, reps: 9 },
    { weight: 62.5, reps: 7 },
  ],
  already: false,
  break_since: null,
  restarted: false,
  plateau_workouts: 5,
  plateau_days: 21,
  plateau_growth_percent: 2,
};

function show(body: object) {
  vi.stubGlobal('fetch', () => Promise.resolve(new Response(JSON.stringify(body))));
  render(<WhySheet exerciseId={3} onClose={vi.fn()} />);
}

test('the verdict comes with its numbers, what to beat and what was not counted', async () => {
  show(why);

  expect(await screen.findByText(/тренировок: 5 и дней: 21.*тренировок: 3, дней: 7/)).toBeTruthy();
  expect(screen.getByText('62,5 кг × 7')).toBeTruthy();
  expect(screen.getByText(/Серые не в счёт: разминка и дроп-сеты\./)).toBeTruthy();
});

test('after a break it says when a verdict appears', async () => {
  show({
    ...why,
    status: 'low_data',
    workouts: 0,
    before: null,
    after: null,
    compared: [],
    goals: [],
    break_since: '2026-11-09',
  });

  expect(await screen.findByText(/Вывод появится после двух тренировок/)).toBeTruthy();
});
