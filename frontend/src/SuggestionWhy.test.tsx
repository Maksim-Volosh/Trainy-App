// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';

import type { Suggestion } from './api/client';
import { SuggestionBlock } from './screens/SuggestionBlock';

afterEach(cleanup);

const first = {
  weight: 20,
  reps_low: 8,
  reps_high: 12,
  sets: 3,
  main: 'first_time_light',
  flags: [],
  would_be: null,
  lead_ins: [],
  next_weight: null,
  scheme: 'straight',
  reasons: [{ code: 'first_time_light', params: {} }],
} as unknown as Suggestion;

test('says why the first weight is light when there is no history to show', () => {
  render(<SuggestionBlock suggestion={first} history={[]} />);
  fireEvent.click(screen.getByRole('button', { name: 'Почему?' }));
  expect(screen.getByText(/Раньше ты не делал это упражнение/)).toBeTruthy();
});

test('shows the latest workout and the one where the heavier weight was done', () => {
  const proven = {
    ...first,
    weight: 25,
    main: 'proven',
    reasons: [{ code: 'proven', params: { usual: '25', last: '22.5', day: '2026-11-20' } }],
  } as unknown as Suggestion;
  const set = (weight: number, reps: number) => ({ type: 'work', weight, reps });
  const history = [
    { performed_on: '2026-12-09', sets: [set(22.5, 10)] },
    { performed_on: '2026-11-27', sets: [set(20, 10)] },
    { performed_on: '2026-11-20', sets: [set(25, 10)] },
  ] as never;
  render(<SuggestionBlock suggestion={proven} history={history} />);

  expect(screen.getByText(/но 20 ноября ты уже работал с 25 кг/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Почему?' }));
  expect(screen.getByRole('heading', { name: '9 декабря' })).toBeTruthy();
  expect(screen.getByRole('heading', { name: '20 ноября' })).toBeTruthy();
  expect(screen.queryByRole('heading', { name: '27 ноября' })).toBeNull();
});
