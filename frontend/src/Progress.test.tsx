// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { ProgressScreen } from './screens/ProgressScreen';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const result = (weight: number) => ({ weight, reps: 8, performed_on: '2026-11-02' });
const weeks = [0, 0, 0, 0, 0, 1, 2, 1].map((workouts, i) => ({
  start: `2026-11-0${i + 1}`,
  workouts,
}));

function server(exercises: object[]) {
  vi.stubGlobal('fetch', () =>
    Promise.resolve(
      new Response(JSON.stringify({ weeks, exercises, stage_start: null, reasons: [] })),
    ),
  );
}

const row = (id: number, name: string, status: string, from: number | null, to: number) => ({
  exercise_id: id,
  name,
  status,
  since: status === 'plateau' || status === 'decline' ? '2020-04-18' : null,
  before: from === null ? null : result(from),
  after: result(to),
  workouts: 12,
  prior: null,
  reasons: [],
  shown_status: status,
  reps_trend: null as object | null,
});

test('the bad news comes first, with since when, and opens its card', async () => {
  server([
    row(1, 'Жим', 'growing', 40, 45),
    row(2, 'Присед', 'plateau', 60, 60),
    row(3, 'Тяга', 'decline', 80, 70),
  ]);
  const onOpen = vi.fn();
  render(<ProgressScreen version={0} onOpen={onOpen} />);

  expect(await screen.findByText('Не растёт 2 из 3.')).toBeTruthy();
  expect(screen.getAllByRole('heading').map((h) => h.textContent)).toEqual([
    'Спад',
    'Без роста',
    'Рост',
  ]);
  expect(screen.queryByText('40×8 → 45×8')).toBeNull();
  fireEvent.click(screen.getByLabelText('Искать упражнение'));
  fireEvent.change(screen.getByLabelText('Поиск упражнения'), { target: { value: 'при' } });
  expect(screen.queryByText('Жим')).toBeNull();
  fireEvent.click(screen.getByText('Присед'));
  expect(onOpen).toHaveBeenCalledWith(2);
  fireEvent.click(screen.getByRole('button', { name: /^плато с 18 апреля 2020.*почему/ }));
  expect(screen.getByRole('dialog', { name: 'Почему такой вывод' })).toBeTruthy();
});

test('a newcomer sees how far the first review is', async () => {
  server([row(1, 'Жим', 'low_data', null, 40)]);
  render(<ProgressScreen version={0} onOpen={vi.fn()} />);

  expect(await screen.findByText('Твой первый разбор')).toBeTruthy();
  expect(screen.getByText(/из 6 тренировок/)).toBeTruthy();
});

test('before any workout the page shows what the first ones will open', async () => {
  server([]);
  render(<ProgressScreen version={0} onOpen={vi.fn()} />);

  expect(await screen.findByText('Твой первый разбор')).toBeTruthy();
  expect(screen.getByText('2-я: первое сравнение')).toBeTruthy();
});

test('more reps beside a standstill are marked, and tapped show the workouts', async () => {
  server([
    {
      ...row(1, 'Жим', 'plateau', 60, 60),
      shown_status: 'holding',
      reps_trend: {
        direction: 'up',
        weight: 60,
        then: 28,
        now: 31,
        weeks: 3,
        workouts: [
          { day: '2020-04-01', reps: [10, 9, 9] },
          { day: '2020-04-22', reps: [11, 10, 10] },
        ],
      },
    },
  ]);
  render(<ProgressScreen version={0} onOpen={vi.fn()} />);

  fireEvent.click(await screen.findByRole('button', { name: /повторы растут/ }));

  expect(screen.getByText('За 3 недели +3 повторения на 60 кг.')).toBeTruthy();
  expect(screen.getByText('11, 10, 10')).toBeTruthy();
  expect(screen.getByRole('button', { name: /^держится/ })).toBeTruthy();
});
