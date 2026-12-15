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
  const onExperience = vi.fn();
  render(
    <HistoryRead
      days={3}
      experience="up_to_year"
      onDays={onDays}
      onExperience={onExperience}
      onDone={vi.fn()}
    />,
  );
  expect(await screen.findByText(/около 3,5 раза в неделю/, {}, { timeout: 4000 })).toBeTruthy();
  expect(screen.getByText(/В анкете было 3, по истории 4/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: '4' }));
  expect(onDays).toHaveBeenCalledWith(4);
  expect(screen.getByText('Грудь 31%')).toBeTruthy();
  // The file spans 3 months but the questionnaire said so too: no disagreement. A longer file is told.
  expect(screen.getByText(/В файле ≈ 3 мес\. тренировок/)).toBeTruthy();
});

test('tells how long the history is and lets the user correct the years of training', async () => {
  vi.stubGlobal('fetch', (url: string) => {
    const respond = (data: unknown) => Promise.resolve(new Response(JSON.stringify(data)));
    if (url === '/api/history') return respond([]);
    if (url === '/api/progress/history') {
      return respond({ ...INSIGHTS, first_day: '2024-11-05', last_day: '2026-12-09' });
    }
    if (url === '/api/profile') return respond({ exercises_with_history: 5, onboarded: false });
    return respond({ exercises: [], stage_start: null, weeks: [] });
  });
  const onExperience = vi.fn();
  render(
    <HistoryRead
      days={3}
      experience="up_to_year"
      onDays={vi.fn()}
      onExperience={onExperience}
      onDone={vi.fn()}
    />,
  );
  expect(
    await screen.findByText(/В файле ≈ 25 мес\. тренировок/, {}, { timeout: 4000 }),
  ).toBeTruthy();
  expect(
    screen.getByText(/В анкете было «занимаюсь до года», по файлу «занимаюсь 1–3 года»/),
  ).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Занимаюсь 1–3 года' }));
  expect(onExperience).toHaveBeenCalledWith('one_to_three');
});
