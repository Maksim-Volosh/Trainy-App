// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { HistoryRead } from './screens/HistoryRead';

const INSIGHTS = {
  first_day: '2026-09-01',
  last_day: '2026-12-08',
  workouts: 133,
  per_week: 3.5,
  most: [{ muscle: 'chest', share: 0.31 }],
  forgotten: [{ muscle: 'calves', share: 0 }],
};

beforeEach(() => {
  vi.stubGlobal('fetch', (url: string) => {
    const respond = (data: unknown) => Promise.resolve(new Response(JSON.stringify(data)));
    if (url === '/api/history') {
      return respond([{ workout_id: 1, day: '2026-12-08', sets: 12000, gold: 1, blue: 0 }]);
    }
    if (url === '/api/progress/history') return respond(INSIGHTS);
    if (url === '/api/profile') return respond({ exercises_with_history: 5, onboarded: false });
    return respond({ exercises: [], stage_start: null, weeks: [] });
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('says how often the user trains by history and lets them correct it', async () => {
  const onDays = vi.fn();
  render(<HistoryRead days={3} onDays={onDays} onDone={vi.fn()} />);
  expect(await screen.findByText(/около 3,5 раза в неделю/, {}, { timeout: 4000 })).toBeTruthy();
  expect(screen.getByText(/В анкете было 3, по истории 4/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: '4' }));
  expect(onDays).toHaveBeenCalledWith(4);
  expect(screen.getByText('Грудь 31%')).toBeTruthy();
});
