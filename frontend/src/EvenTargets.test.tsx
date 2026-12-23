// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import type { Suggestion, Workout } from './api/client';
import { WorkoutScreen } from './screens/WorkoutScreen';
import { COACH, SETTINGS, WORKOUT } from './testData';

let workout: Workout;
const sent: { url: string; body: unknown }[] = [];

const SUGGESTION: Suggestion = {
  weight: 60,
  previous_weight: 60,
  next_weight: 62.5,
  reps_low: 8,
  reps_high: 12,
  sets: 3,
  scheme: 'straight',
  lead_ins: [],
  reasons: [{ rule: 'double_progression', code: 'add_reps', weight: 60, params: {} }],
  flags: [],
  options: [],
  main: 'add_reps',
  would_be: null,
  limit: null,
  targets: {
    mode: 'grow',
    reps: [11, 10, 10],
    ceiling: 12,
    goal: 31,
    best: 30,
    basis: ['2026-12-05'],
    lowered: false,
    filled: false,
    open_last: true,
    stale: 0,
    stalled: 0,
  },
};

const ROWS = [
  { weight: 60, reps: 11, type: 'work', open_to: null },
  { weight: 60, reps: 10, type: 'work', open_to: null },
  { weight: 60, reps: 10, type: 'work', open_to: 12 },
] as Workout['exercises'][0]['planned'];

const set = (id: number, reps: number) => ({
  id,
  client_key: `key-${id}`,
  type: 'work' as const,
  weight: 60,
  reps,
  reps_in_reserve: null,
  note: null,
  record: null,
});

beforeEach(() => {
  workout = { ...structuredClone(WORKOUT), source: 'program' };
  Object.assign(workout.exercises[0], {
    suggestion: structuredClone(SUGGESTION),
    planned: structuredClone(ROWS),
    recent: [{ performed_on: '2026-12-05', sets: [set(1, 12), set(2, 10), set(3, 8)] }],
  });
  localStorage.clear();
  sent.length = 0;
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    sent.push({ url, body: init.body ? JSON.parse(init.body as string) : undefined });
    const respond = (data: unknown) => Promise.resolve(new Response(JSON.stringify(data)));
    if (url === '/api/settings') return respond(SETTINGS);
    if (url === '/api/coach-settings') return respond(COACH);
    if (url === '/api/profile') return respond({ experience: 'beginner' });
    return respond(workout);
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function open() {
  render(
    <WorkoutScreen
      id={11}
      version={0}
      onPick={() => undefined}
      onOpenExercise={() => undefined}
      onOpenHistory={() => undefined}
      onFinished={() => undefined}
      onDeleted={() => undefined}
    />,
  );
  await screen.findByText('Жим штанги лёжа');
}

const rows = () =>
  [...document.querySelectorAll('.left-row span:last-child')].map((row) => row.textContent);

test('asks for even sets and leaves the last one open', async () => {
  await open();

  expect(screen.getByText('60 кг × 11, 10, 10')).toBeTruthy();
  expect(screen.getByText(/Не выжимай первый подход/)).toBeTruthy();
  // Not even a beginner is told to beat last time beside the targets.
  expect(screen.queryByText(/Прошлый раз/)).toBeNull();
  expect(screen.getByLabelText<HTMLInputElement>('Повторения').value).toBe('11');
  expect(rows()).toEqual(['60 кг × 10', '60 кг × 10–12']);
});

test('says before the last set that it is open', async () => {
  Object.assign(workout.exercises[0], {
    sets: [set(31, 11), set(32, 10)],
    planned: structuredClone(ROWS).slice(2),
  });
  await open();

  expect(screen.getByText('Последний подход: сколько сможешь, до 12.')).toBeTruthy();
});

test('closes the exercise with the verdict, not with a promise of its own', async () => {
  Object.assign(workout.exercises[0], {
    sets: [set(31, 12), set(32, 12), set(33, 13)],
    planned: [],
    verdict: { code: 'raise', params: { high: '12', next: '62.5', over: '13', targets: '' } },
  });
  await open();

  expect(screen.getByText('Все подходы по 12. Значит, пора 62,5 кг.')).toBeTruthy();
  expect(screen.getByText(/13 — больше 12, засчитано/)).toBeTruthy();
  expect(screen.queryByText(/повысим вес/)).toBeNull();
});

test.each([
  ['below', { targets: '11, 11, 10' }, /Цель та же/],
  ['below', { targets: '11, 11, 10', moved: '1' }, /В следующий раз 11, 11, 10/],
  ['missed', { low: '8', targets: '11, 11, 10', moved: '1' }, /тот же вес: 11, 11, 10/],
  ['same', { total: '24', held: '1' }, /Уровень держим: 24/],
  ['same', { total: '30', less: '1' }, /Почти как в лучшей.*30, на 1 меньше/],
  ['goal_met', { total: '22', more: '1', done: '2', sets: '3' }, /22 повторения за 2 из 3/],
] as const)('the words of %s agree with the next goal', async (code, params, words) => {
  Object.assign(workout.exercises[0], {
    sets: [set(31, 10), set(32, 10), set(33, 9)],
    planned: [],
    verdict: { code, params },
  });
  await open();

  expect(screen.getByText(words)).toBeTruthy();
});

test('offers to stay or to try the next weight to someone stuck', async () => {
  const suggestion = workout.exercises[0].suggestion!;
  suggestion.options = [{ choice: 'stuck', weight: 62.5, reps_high: null }];
  suggestion.targets!.stale = 4;
  await open();

  expect(screen.getByText(/Уже 4 тренировки почти у верха/)).toBeTruthy();
  fireEvent.click(screen.getByText('Попробовать 62,5 кг'));
  expect(screen.getByLabelText<HTMLInputElement>('Вес, кг').value).toBe('62,5');
  expect(screen.getByLabelText<HTMLInputElement>('Повторения').value).toBe('8');
  expect(screen.getByText('62,5 кг × от 8')).toBeTruthy();
});

test('tells someone standing still what to change', async () => {
  workout.exercises[0].suggestion!.targets!.stalled = 6;
  await open();

  expect(screen.getByText(/Уже 6 тренировок с этим весом без нового лучшего/)).toBeTruthy();
  expect(screen.queryByText(/Попробовать/)).toBeNull();
});

test('explains before going back to the former targets', async () => {
  await open();
  fireEvent.click(screen.getByText('Почему?'));
  fireEvent.click(screen.getByText('Хочу как раньше'));
  expect(screen.getByText('Почему ровные подходы')).toBeTruthy();

  fireEvent.click(screen.getByText('Оставить'));
  expect(screen.queryByText('Почему ровные подходы')).toBeNull();

  fireEvent.click(screen.getByText('Хочу как раньше'));
  fireEvent.click(screen.getByText('Вернуть как раньше'));

  expect(await screen.findByText(/всё как раньше/)).toBeTruthy();
  const saved = sent.find(
    (r) => r.url === `/api/exercises/${workout.exercises[0].exercise_id}/even-targets`,
  );
  expect(saved?.body).toEqual({ on: false });
});

test('without a connection the sets left keep their goals by place', async () => {
  await open();
  vi.stubGlobal('fetch', () => new Promise(() => undefined));
  fireEvent.click(screen.getByLabelText('Записать подход 1'));

  // The set sent was 11; the next one still asks for its own 10, not a repeat.
  expect(screen.getByLabelText<HTMLInputElement>('Повторения').value).toBe('10');
  expect(rows()).toEqual(['60 кг × 10–12']);
});
