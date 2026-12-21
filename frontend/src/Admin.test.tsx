// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { Admin } from './screens/Admin';

const COUNTS = [{ key: 'registered', count: 4 }];
const STATS = {
  days: 30,
  users_total: 4,
  users_new: 2,
  active_today: 1,
  active_week: 3,
  workouts_total: 20,
  workouts_period: 9,
  sets_total: 200,
  sets_period: 90,
  avg_minutes: 52,
  avg_sets_per_workout: 10,
  adherence: 70,
  planned_minutes: 45,
  real_minutes: 58,
  compared_workouts: 6,
  training_now: [{ name: 'Аня', minutes: 25 }],
  funnel: [
    { key: 'registered', count: 4 },
    { key: 'onboarded', count: 3 },
  ],
  weekly: [{ week_start: '2026-12-14', new_users: 1, active_users: 2, workouts: 5, sets: 50 }],
  exercise_times: [{ name: 'Жим лёжа', count: 5, avg_minutes: 7.5 }],
  suggestion_outcomes: COUNTS,
  suggestion_reasons: COUNTS,
  replace_reasons: [],
  pain_areas: [],
  replaced_exercises: [],
  daily_opens: [],
  tour: [],
  onboarding_steps: [],
  path_done: [],
  path_skipped: [],
  at_risk: 1,
  pending_requests: 0,
  db_megabytes: 12,
  reminders_on: 1,
  reminders_sent_week: 3,
  feedback_week: 0,
};
const SURVEY = {
  touches: [
    { label: 'день 1', sent: 2, answered: 1 },
    { label: 'день 7', sent: 0, answered: 0 },
  ],
  questions: [
    {
      touch: 't1',
      touch_label: 'день 1',
      question: 'Всё было понятно?',
      choices: [{ label: 'Кое-что запутало', count: 1 }],
    },
  ],
  ellis: { very: 1, somewhat: 2, nothing: 0, started: 8 },
  problems: [{ number: 3, name: 'Жизнь мешает, перерывы', count: 2 }],
  texts: [
    {
      name: 'Саша',
      touch_label: 'день 1',
      question: 'Всё было понятно?',
      choice: 'Кое-что запутало',
      text: 'не нашёл кнопку',
      created_at: '2026-12-23T10:00:00Z',
    },
  ],
  off: 1,
};
const requested: string[] = [];

beforeEach(() => {
  requested.length = 0;
  vi.stubGlobal('fetch', (url: string) => {
    requested.push(url);
    const body = url.includes('/admin/stats')
      ? STATS
      : url.includes('/admin/people')
        ? []
        : url.includes('/admin/survey')
          ? SURVEY
          : {
              users_total: 4,
              users_week: 2,
              workouts_total: 20,
              workouts_week: 5,
              users: [],
              feedback: [],
            };
    return Promise.resolve(
      new Response(JSON.stringify(body), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('shows who trains now, leaves the owner out by default and compares the time', async () => {
  render(<Admin version={0} />);
  expect(await screen.findByText('Аня')).toBeTruthy();
  expect(requested.some((url) => url.includes('without_me=true'))).toBe(true);

  fireEvent.click(screen.getByRole('checkbox'));
  expect(await screen.findByText('Аня')).toBeTruthy();
  expect(requested.some((url) => url.includes('without_me=false'))).toBe(true);

  fireEvent.click(screen.getByRole('button', { name: 'Время' }));
  expect(await screen.findByText('По расчёту')).toBeTruthy();
  expect(screen.getByText('Жим лёжа (5)')).toBeTruthy();
});

test('the survey section shows the leading problem, the answers and the words', async () => {
  render(<Admin version={0} />);
  fireEvent.click(await screen.findByRole('button', { name: 'Опрос' }));
  expect(await screen.findByText('3. Жизнь мешает, перерывы')).toBeTruthy();
  expect(screen.getByText('1 из 2')).toBeTruthy();
  expect(screen.getByText('не нашёл кнопку')).toBeTruthy();
  expect(screen.getByText('33 %')).toBeTruthy();
  expect(screen.getByText('13 %')).toBeTruthy();
  expect(requested.some((url) => url.includes('/admin/survey?without_me=true'))).toBe(true);
});
