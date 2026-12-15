// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import { ExerciseCard } from './screens/ExerciseCard';

const card = {
  id: 289,
  name: 'Бег на беговой дорожке',
  name_en: null,
  primary_muscles: ['quadriceps'],
  secondary_muscles: [],
  equipment: 'bodyweight',
  movement_type: 'other',
  is_compound: false,
  is_custom: false,
  record_type: 'cardio',
  has_distance: true,
  images: [],
  slug: 'g-38642205ed',
  technique: ['a'],
  technique_mistakes: ['b'],
  technique_tips: ['c'],
  defaults: { step: 2.5, rest_seconds: 90, weight_type: 'added' },
  settings: { step: null, rest_seconds: null, weight_type: null, note: null },
  history: [],
  suggestion: {
    weight: null,
    previous_weight: null,
    next_weight: null,
    reps_low: 8,
    reps_high: 12,
    sets: 3,
    scheme: 'straight',
    lead_ins: [],
    reasons: [],
    flags: [],
    options: [],
    main: 'first_time',
    would_be: null,
    limit: null,
  },
  status: 'low_data',
  status_since: null,
  status_history: [],
  working_weight: null,
  best_weight: null,
  best_estimate: null,
};
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
for (const kind of ['cardio', 'time', 'reps', 'flex'])
  test('the card of an exercise recorded as ' + kind + ' opens', async () => {
    vi.stubGlobal('fetch', () =>
      Promise.resolve(
        new Response(JSON.stringify({ ...card, record_type: kind }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      ),
    );
    render(<ExerciseCard id={289} version={0} onDeleted={vi.fn()} onSaved={vi.fn()} />);
    expect(await screen.findByRole('heading', { name: /Бег/ })).toBeTruthy();
  });
