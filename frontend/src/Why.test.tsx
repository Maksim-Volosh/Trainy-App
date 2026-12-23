// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { WhySheet } from './screens/Why';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const point = { day: '2020-04-18', level: 91, set_date: '2020-04-06', weight: 70, reps: 9 };
const why = {
  status: 'decline',
  since: '2020-04-18',
  low_data: null,
  workouts: 18,
  settled: 0,
  window: 3,
  grow_percent: 8,
  slow_percent: null,
  last_date: '2020-11-02',
  then: point,
  now: { ...point, day: '2020-11-02', level: 82 },
  stage_start: null,
  prior: null,
  reasons: [],
  stage_paused_on: null,
  change: null,
  shown_status: 'decline',
  reps_trend: null,
  trend: ['2020-04-18', '2020-11-02'].map((date, i) => ({
    date,
    e1rm: i ? 82 : 91,
    weight: 70,
    reps: 8,
  })),
};

function show(body: object) {
  vi.stubGlobal('fetch', () => Promise.resolve(new Response(JSON.stringify(body))));
  render(<WhySheet exerciseId={3} onClose={vi.fn()} />);
}

test('a decline says since when, both levels and what ends it', async () => {
  show(why);

  expect(await screen.findByText(/Разница −10\s% — обычный результат снизился/)).toBeTruthy();
  expect(screen.getByText(/2 ноября 2020: 70 кг × 8/)).toBeTruthy();
});

test('says why nothing is to be changed while training is uneven', async () => {
  vi.stubGlobal('fetch', (url: string) =>
    Promise.resolve(
      new Response(
        JSON.stringify(
          url.includes('/why')
            ? { ...why, change: 'regular' }
            : {
                history: [],
                suggestion: {
                  weight: 60,
                  reps_low: 8,
                  reps_high: 12,
                  sets: 3,
                  scheme: 'straight',
                  lead_ins: [],
                  reasons: [
                    { rule: 'double_progression', code: 'add_reps', weight: 60, params: {} },
                  ],
                  flags: [],
                  options: [],
                  main: 'add_reps',
                  would_be: null,
                  limit: null,
                  previous_weight: 60,
                  next_weight: 62.5,
                },
              },
        ),
      ),
    ),
  );
  render(<WhySheet exerciseId={3} onClose={vi.fn()} />);

  expect(await screen.findByText('Что делать')).toBeTruthy();
  expect(await screen.findByText(/перейдём на 62,5 кг/)).toBeTruthy();
  expect(screen.getByText(/прибавке мешают пропуски/)).toBeTruthy();
});

test('after a pause it says why there is no verdict', async () => {
  show({
    ...why,
    status: 'low_data',
    shown_status: 'low_data',
    since: null,
    low_data: 'returning',
    then: null,
  });

  expect(await screen.findByText(/вернулся к упражнению после паузы/)).toBeTruthy();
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

  expect(
    await screen.findByText(/До него ты делал 70 кг × 10, этот результат пока не вернул/),
  ).toBeTruthy();
  expect(
    screen.getByText(/Был перерыв: с 16 июля 2020 по 3 сентября 2020 тренировок не было/),
  ).toBeTruthy();
  expect(screen.getByText(/на мышцу «Грудь»: 4,7/)).toBeTruthy();
});

test('a pause and the reasons are told only where something stands in the way', async () => {
  show({
    ...why,
    status: 'growing',
    shown_status: 'growing',
    stage_start: '2020-09-03',
    stage_paused_on: '2020-07-16',
    prior: { day: '2020-04-18', weight: 70, reps: 10, regained: true },
    reasons: [{ code: 'volume', count: null, total: null, value: 3, muscle: 'chest', day: null }],
  });

  expect(await screen.findByText(/уверенный рост/)).toBeTruthy();
  expect(screen.queryByText(/Был перерыв/)).toBeNull();
  expect(screen.queryByText(/на мышцу «Грудь»/)).toBeNull();
});

test('a pause says what it may do to growth', async () => {
  show({
    ...why,
    status: 'slow',
    shown_status: 'slow',
    stage_start: '2020-09-03',
    stage_paused_on: '2020-07-16',
    prior: { day: '2020-04-18', weight: 70, reps: 10, regained: false },
    reasons: [],
  });

  expect(await screen.findByText(/прибавка может быть небольшой/)).toBeTruthy();
});

test('the chart shows the two groups that are compared', async () => {
  const six = [80, 82, 78, 88, 90, 86].map((e1rm, i) => ({
    date: `2020-11-0${i + 1}`,
    e1rm,
    weight: 70,
    reps: 8,
  }));
  show({
    ...why,
    status: 'growing',
    shown_status: 'growing',
    trend: six,
    then: { ...point, day: '2020-11-03', level: 80 },
    now: { ...point, level: 88 },
  });

  expect(await screen.findByText('раньше 80')).toBeTruthy();
  expect(screen.getByText('сейчас 88')).toBeTruthy();
  expect(screen.getByText(/раньше 80 кг, сейчас 88 кг/)).toBeTruthy();
  expect(screen.getByText(/от \+8\s% это растёт, от −8\s% это спад/)).toBeTruthy();
});

test('the reasons are told in the conclusion, once and without a list of their own', async () => {
  show({
    ...why,
    status: 'plateau',
    shown_status: 'plateau',
    reasons: [
      { code: 'irregular', count: null, total: null, value: 1.2, muscle: null, day: null },
      { code: 'rare', count: 5, total: 12, value: null, muscle: null, day: null },
    ],
  });

  expect(await screen.findByText(/делаешь редко: тренировок с ним 5/)).toBeTruthy();
  expect(screen.queryByText('Вероятные причины')).toBeNull();
  expect(screen.queryByText(/Ходишь неровно/)).toBeNull();
});

test('says so when the results jump about', async () => {
  const spread = [64, 67, 60, 64, 63].map((e1rm, i) => ({
    date: `2020-11-0${i + 1}`,
    e1rm,
    weight: 70,
    reps: 8,
  }));
  show({ ...why, status: 'plateau', shown_status: 'plateau', trend: spread });

  expect(await screen.findByText(/Результаты скачут, старайся делать ровные подходы/)).toBeTruthy();
});

test('a steady chart does not claim that the results jump about', async () => {
  const steady = [63, 64, 63, 64, 63].map((e1rm, i) => ({
    date: `2020-11-0${i + 1}`,
    e1rm,
    weight: 70,
    reps: 8,
  }));
  show({ ...why, status: 'plateau', shown_status: 'plateau', trend: steady });

  expect(await screen.findByText(/5 ноября 2020: 70 кг × 8/)).toBeTruthy();
  expect(screen.queryByText(/Результаты скачут/)).toBeNull();
});
