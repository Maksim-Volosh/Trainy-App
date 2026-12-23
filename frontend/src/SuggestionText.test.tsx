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
  const history = [
    {
      workout_id: 1,
      performed_on: '2026-12-08',
      sets: [set(10), set(9), set(9)],
      light_week: false,
    },
  ];

  render(<SuggestionBlock suggestion={suggestion} history={history} compact beginner />);
  expect(screen.getByText(/Прошлый раз: 10, 9, 9/)).toBeTruthy();
  cleanup();
  render(<SuggestionBlock suggestion={suggestion} history={history} compact />);
  expect(screen.queryByText(/Прошлый раз: 10, 9, 9/)).toBeNull();
  cleanup();
});

test('the next weight is not spoken of while the weight is new', async () => {
  const { render, screen, cleanup } = await import('@testing-library/react');
  const { SuggestionBlock } = await import('./screens/SuggestionBlock');
  const suggestion = (code: string) =>
    ({
      weight: 20,
      reps_low: 8,
      reps_high: 12,
      sets: 3,
      main: code,
      lead_ins: [],
      flags: [],
      would_be: null,
      limit: null,
      options: [],
      next_weight: 22.5,
      reasons: [{ code, rule: 'double_progression', params: { top: '12', step: '2.5' } }],
    }) as unknown as Suggestion;
  render(<SuggestionBlock suggestion={suggestion('top_reached')} compact />);
  expect(screen.queryByText(/22,5/)).toBeNull();
  cleanup();
  render(<SuggestionBlock suggestion={suggestion('add_reps')} compact />);
  screen.getByText('Когда 12 станет получаться во всех подходах, перейдём на 22,5 кг.');
  cleanup();
});
