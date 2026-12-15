// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import type { WorkoutExercise } from './api/client';
import { WORKOUT } from './testData';
import type { ExerciseActions } from './screens/ExerciseBlock';
import { TimedBlock } from './screens/TimedBlock';

afterEach(cleanup);

const base = WORKOUT.exercises[0];

function make(kind: WorkoutExercise['record_type'], extra: Partial<WorkoutExercise> = {}) {
  return {
    ...base,
    record_type: kind,
    name: 'Упражнение',
    plan: { scheme: 'straight', sets: 3, reps_low: 0, reps_high: 0 },
    suggestion: null,
    planned: [],
    sets: [],
    recent: [],
    ...extra,
  } as WorkoutExercise;
}

function show(item: WorkoutExercise) {
  const log = vi.fn<(values: unknown, drop: boolean, key: string) => Promise<boolean>>(() =>
    Promise.resolve(true),
  );
  const actions = { log, open: vi.fn(), history: vi.fn() } as unknown as ExerciseActions;
  render(<TimedBlock item={item} active actions={actions} />);
  return log;
}

test('cardio with kilometres asks for them, one without does not', () => {
  show(make('cardio', { has_distance: true }));
  expect(screen.getByText(/Километры/)).toBeTruthy();
  cleanup();
  show(make('cardio', { has_distance: false }));
  expect(screen.queryByText(/Километры/)).toBeNull();
});

test('cardio is one set: after it the form is gone and no rest starts', async () => {
  const log = show(make('cardio', { has_distance: true }));
  fireEvent.click(screen.getByRole('button', { name: /Записать/ }));
  // the second argument is "no rest after this one"
  expect(log.mock.calls[0][1]).toBe(true);
  cleanup();
  show(
    make('cardio', {
      sets: [
        {
          id: 1,
          client_key: null,
          type: 'work',
          weight: 0,
          reps: 1200,
          reps_in_reserve: null,
          note: null,
          distance_km: null,
          timed: false,
          record: null,
        },
      ],
    }),
  );
  expect(screen.queryByRole('button', { name: /Записать/ })).toBeNull();
});

test('repetitions only has no clock and no goal when there is none', () => {
  show(make('reps'));
  expect(screen.queryByText(/Секундомер/)).toBeNull();
  expect(screen.queryByText(/Цель/)).toBeNull();
  expect(screen.getByText('Повторы')).toBeTruthy();
});

test('repetitions or time switches between the two and logs which it was', () => {
  const log = show(make('flex'));
  fireEvent.click(screen.getByRole('button', { name: 'Секунды' }));
  expect(screen.getByText(/Секундомер/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: /Записать/ }));
  expect(log.mock.calls[0][0]).toMatchObject({ timed: true, weight: 0 });
});
