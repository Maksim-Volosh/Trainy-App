// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { WhySheet } from './screens/Why';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const point = { day: '2020-04-18', level: 91, set_date: '2020-04-06', weight: 70, reps: 9 };
const workout = {
  date: '2020-11-02',
  latest: true,
  sets: [
    { type: 'warmup', weight: 20, reps: 10, role: 'warmup' },
    { type: 'work', weight: 60, reps: 8, role: 'best' },
  ],
};
const why = {
  status: 'decline',
  since: '2020-04-18',
  low_data: null,
  workouts: 18,
  last_date: '2020-11-02',
  then: point,
  now: { ...point, day: '2020-11-02', level: 82 },
  needed: 86.4,
  compared: [workout],
  goals: [{ weight: 70, reps: 8, workouts: 2, becomes: 'plateau' }],
  actions: false,
  stage_start: null,
  prior: null,
  reasons: [],
  peak: null,
  stage_paused_on: null,
  trend: {
    points: ['2020-04-18', '2020-11-02'].map((date, i) => ({
      date,
      e1rm: i ? 82 : 91,
      weight: 70,
      reps: 8,
      set_date: date,
    })),
    change_percent: -10,
    since: '2020-04-18',
  },
};

function show(body: object) {
  vi.stubGlobal('fetch', () => Promise.resolve(new Response(JSON.stringify(body))));
  render(<WhySheet exerciseId={3} onClose={vi.fn()} />);
}

test('a decline says since when, both levels and what ends it', async () => {
  show(why);

  expect(await screen.findByText(/на 10\s% ниже\./)).toBeTruthy();
  expect(screen.getByText('спад с 18 апреля 2020')).toBeTruthy();
  expect(screen.getByText(/2 ноября 2020: уровень 82 кг/)).toBeTruthy();
  expect(screen.getByText(/на двух следующих тренировках: станет «стоит на месте»/)).toBeTruthy();
});

test('without a reachable goal it promises none', async () => {
  show({ ...why, goals: [] });

  expect(await screen.findByText(/это не изменить.*выше 86,4 кг, сейчас 82 кг/)).toBeTruthy();
});

test('after a pause it says why there is no verdict', async () => {
  show({
    ...why,
    status: 'low_data',
    since: null,
    low_data: 'returning',
    then: null,
    needed: null,
    compared: [],
    goals: [],
  });

  expect(await screen.findByText(/вернулся после паузы/)).toBeTruthy();
});

test('after a long pause it shows the stage, what was before it and the reasons', async () => {
  show({
    ...why,
    stage_start: '2020-09-03',
    stage_paused_on: '2020-07-16',
    prior: { day: '2020-04-18', weight: 70, reps: 10, regained: false },
    reasons: [
      {
        code: 'volume',
        count: null,
        total: null,
        value: 4.7,
        muscle: 'chest',
        day: null,
      },
    ],
  });

  expect(await screen.findByText(/До перерыва: 70 кг × 10 — ещё не вернул/)).toBeTruthy();
  expect(screen.getByText(/на мышцу «Грудь»: 4,7/)).toBeTruthy();
  expect(screen.getByText(/с 16 июля 2020 тренировок не было/)).toBeTruthy();
});
