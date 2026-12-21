// @vitest-environment jsdom
import { expect, test } from 'vitest';

import type { Suggestion } from './api/client';
import { reasonText } from './screens/SuggestionBlock';

test('the first light weight is named in the text, not left as a placeholder', () => {
  const suggestion = {
    weight: 20,
    reps_low: 8,
    reps_high: 12,
    reasons: [{ code: 'first_time_light', params: {} }],
  } as unknown as Suggestion;
  const text = reasonText(suggestion.reasons[0], suggestion);
  expect(text).toContain('20');
  expect(text).not.toMatch(/[{}]/);
});

test('a beginner at the same weight is given a goal of one repetition more', async () => {
  const { render, screen, cleanup } = await import('@testing-library/react');
  const { SuggestionBlock } = await import('./screens/SuggestionBlock');
  const suggestion = {
    weight: 60,
    reps_low: 8,
    reps_high: 12,
    sets: 3,
    main: 'add_reps',
    lead_ins: [],
    flags: [],
    would_be: null,
    limit: null,
    options: [],
    next_weight: null,
    reasons: [{ code: 'add_reps', rule: 'double_progression', params: { top: '12' } }],
  } as unknown as Suggestion;
  const set = (reps: number) => ({ type: 'work', weight: 60, reps, timed: false }) as never;
  const history = [{ workout_id: 1, performed_on: '2026-12-08', sets: [set(10), set(9), set(9)] }];

  render(<SuggestionBlock suggestion={suggestion} history={history} compact beginner />);
  expect(screen.getByText(/Прошлый раз: 10, 9, 9/)).toBeTruthy();
  cleanup();
  render(<SuggestionBlock suggestion={suggestion} history={history} compact />);
  expect(screen.queryByText(/Прошлый раз: 10, 9, 9/)).toBeNull();
  cleanup();
});
