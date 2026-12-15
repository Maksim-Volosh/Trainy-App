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
