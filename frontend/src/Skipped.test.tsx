// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { useState } from 'react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import type { Workout } from './api/client';
import { SkippedList, unfinishedOf, WhySkipped } from './screens/Skipped';
import { WORKOUT } from './testData';

const base = WORKOUT.exercises[0];
const set = (id: number, type = 'work') =>
  ({ id, type, weight: 40, reps: 10, reps_in_reserve: null, note: null, record: null }) as never;
const item = (id: number, name: string, done: number, more = {}) => ({
  ...base,
  id,
  name,
  sets: Array.from({ length: done }, (_, index) => set(id * 10 + index)),
  ...more,
});
const workout = (exercises: ReturnType<typeof item>[], more = {}): Workout => ({
  ...WORKOUT,
  exercises,
  ...more,
});

let puts: string[];
let served: Workout;
beforeEach(() => {
  puts = [];
  localStorage.clear();
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    const { reason } = JSON.parse(init.body as string) as { reason: 'sick' };
    puts.push(`${url} ${reason}`);
    const id = Number(url.split('/').at(-2));
    served = {
      ...served,
      exercises: served.exercises.map((e) => (e.id === id ? { ...e, hardship: reason } : e)),
    };
    return Promise.resolve(new Response(JSON.stringify(served)));
  });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function Page({ start }: { start: Workout }) {
  const [now, setNow] = useState(start);
  return <WhySkipped workout={now} onAnswered={setNow} />;
}

test('asks once for everything left undone and says that the answer is kept', async () => {
  served = workout([item(1, 'Тяга', 2), item(2, 'Бицепс', 0), item(3, 'Жим', 3)]);
  render(<Page start={served} />);
  screen.getByText('2 из 3');
  screen.getByText('не начато');
  expect(screen.queryByText('Жим')).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: 'Что-то болело' }));
  await screen.findByText('Записал: что-то болело');
  expect(puts).toEqual([
    '/api/workouts/11/exercises/1/hardship discomfort',
    '/api/workouts/11/exercises/2/hardship discomfort',
  ]);
  expect(screen.queryByText('Что помешало?')).toBeNull();
});

test('"just so" closes the question for good and sends nothing', () => {
  served = workout([item(1, 'Тяга', 2)]);
  render(<Page start={served} />);
  fireEvent.click(screen.getByRole('button', { name: 'Просто так' }));
  screen.getByText('Записал: просто так');
  cleanup();
  render(<Page start={served} />);
  expect(screen.queryByText('Что помешало?')).toBeNull();
  expect(puts).toEqual([]);
});

test('does not ask about what was explained or chosen during the workout', () => {
  const names = (value: Workout) => unfinishedOf(value).map((one) => one.name);
  expect(names(workout([item(1, 'Тяга', 1, { hardship: 'no_time' })]))).toEqual([]);
  expect(names(workout([item(1, 'Тяга', 1, { pain_today: true })]))).toEqual([]);
  // Replaced after a set: the reason was asked then, the rest is done by the other exercise.
  expect(
    names(workout([item(1, 'Тяга', 1), item(2, 'Тяга гантели', 3, { replaced_name: 'Тяга' })])),
  ).toEqual([]);
  // Skipped on purpose without a reason.
  expect(
    names(workout([], { removed: [{ exercise_id: 9, name: 'Бицепс', reason: null }] })),
  ).toEqual([]);
});

test('the list tells the reasons in the past', () => {
  const removed = [{ exercise_id: 9, name: 'Бицепс', reason: 'discomfort' }];
  render(<SkippedList workout={workout([], { removed })} />);
  screen.getByText('Что-то болело');
});
