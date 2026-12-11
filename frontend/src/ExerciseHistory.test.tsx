// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { ExerciseHistory } from './screens/ExerciseHistory';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('lists every workout with the exercise and opens the one tapped', async () => {
  const set = {
    type: 'work',
    weight: 40,
    reps: 10,
    reps_in_reserve: null,
    note: null,
    record: null,
  };
  const exercise = {
    name: 'Жим штанги лёжа',
    history: [
      { workout_id: 7, performed_on: '2026-12-08', sets: [set, set] },
      { workout_id: 5, performed_on: '2026-12-01', sets: [{ ...set, weight: 37.5 }] },
    ],
  };
  vi.stubGlobal('fetch', () => Promise.resolve(new Response(JSON.stringify(exercise))));
  const onOpen = vi.fn();
  render(<ExerciseHistory id={3} version={0} onOpen={onOpen} />);

  expect(await screen.findByText('Жим штанги лёжа')).toBeTruthy();
  fireEvent.click(screen.getByText('37,5 кг × 10'));
  expect(onOpen).toHaveBeenCalledWith(5);
});
