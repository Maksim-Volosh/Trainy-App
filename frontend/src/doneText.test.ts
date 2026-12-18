import { expect, test } from 'vitest';

import type { WorkoutExercise } from './api/client';
import { doneText } from './screens/ExerciseBlock';

const set = (weight: number, reps: number) => ({ type: 'work', weight, reps }) as const;

function item(main: string, reps: number[], previous = 60): WorkoutExercise {
  return {
    plan: { scheme: 'straight', sets: 3, reps_low: 8, reps_high: 12 },
    suggestion: { main, weight: 65, previous_weight: previous },
    sets: reps.map((r) => set(65, r)),
  } as unknown as WorkoutExercise;
}

test('a new weight done for the range is the working one now', () => {
  expect(doneText(item('top_reached', [8, 8, 8]), false)).toContain('теперь твой рабочий');
  expect(doneText(item('new_weight_again', [9, 8, 8], 65), false)).toContain('теперь твой рабочий');
});

test('a first workout with a new weight under the range is said to be one', () => {
  expect(doneText(item('top_reached', [8, 7, 6]), false)).toContain('Первая тренировка');
});

test('a weight that is not new gets the usual words', () => {
  expect(doneText(item('add_reps', [8, 7, 6], 65), false)).toBe('Все подходы сделаны.');
});
