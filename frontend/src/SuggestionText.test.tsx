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
