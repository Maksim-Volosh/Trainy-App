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
    near_top: false,
  },
};

const ROWS = [
  { weight: 60, reps: 11, type: 'work', open_to: 12 },
  { weight: 60, reps: 10, type: 'work', open_to: 12 },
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

test('asks for even sets as the least to be done', async () => {
  await open();

  expect(screen.getByText('60 кг × 11+, 10+, 10+')).toBeTruthy();
  expect(screen.getByText(/Это минимум, можно больше. В первых подходах оставляй/)).toBeTruthy();
  // Not even a beginner is told to beat last time beside the targets.
  expect(screen.queryByText(/Прошлый раз/)).toBeNull();
  expect(screen.getByLabelText<HTMLInputElement>('Повторения').value).toBe('11');
  expect(rows()).toEqual(['60 кг × 10+', '60 кг × 10+']);
});

test('says before the last set that it is open', async () => {
  Object.assign(workout.exercises[0], {
    sets: [set(31, 11), set(32, 10)],
    planned: structuredClone(ROWS).slice(2),
  });
  await open();

  expect(screen.getByText('Последний: до отказа, но не больше 12.')).toBeTruthy();
});

test('closes the exercise with the verdict, not with a promise of its own', async () => {
  Object.assign(workout.exercises[0], {
    sets: [set(31, 12), set(32, 12), set(33, 13)],
    planned: [],
    verdict: { code: 'raise', params: { high: '12', next: '62.5', over: '13', targets: '' } },
  });
  await open();

  expect(screen.getByText('Отлично! В следующий раз 62,5 кг.')).toBeTruthy();
  expect(screen.getByText(/13, засчитано! Больше 12/)).toBeTruthy();
  expect(screen.queryByText(/повысим вес/)).toBeNull();
});

test.each([
  ['below', {}, 'Сегодня меньше обычного. Бывает: сон, еда, день.'],
  ['missed', { low: '8' }, 'Сегодня было тяжело. Вес пока оставим.'],
  ['same', { total: '30' }, '30 повторений. Уровень держится, это тоже результат.'],
  ['new_taken', { weight: '62.5' }, 'Новый вес взят!'],
  [
    'goal_met',
    { total: '34', more: '3', try: '62.5' },
    '34 повторения: на 3 больше лучшей из последних тренировок! В следующий раз можно попробовать 62,5 кг.',
  ],
] as const)('the last words: %s', async (code, params, words) => {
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

  expect(
    screen.getByText(/Уже 4 тренировки почти у верха. Можно попробовать 62,5 кг/),
  ).toBeTruthy();
  fireEvent.click(screen.getByText('Попробовать 62,5 кг'));
  expect(screen.getByLabelText<HTMLInputElement>('Вес, кг').value).toBe('62,5');
  expect(screen.getByLabelText<HTMLInputElement>('Повторения').value).toBe('8');
  expect(screen.getByText('62,5 кг × 8+, 8+, 8+')).toBeTruthy();
});

test('tells someone standing still what to change', async () => {
  workout.exercises[0].suggestion!.targets!.stalled = 6;
  await open();

  expect(screen.getByText(/6 тренировок без роста, так бывает/)).toBeTruthy();
  expect(screen.queryByText(/Попробовать/)).toBeNull();
});

test('right after coming close to the top the next weight is a choice', async () => {
  const suggestion = workout.exercises[0].suggestion!;
  suggestion.options = [{ choice: 'stuck', weight: 62.5, reps_high: null }];
  suggestion.targets!.near_top = true;
  await open();

  expect(screen.getByText(/Почти все подходы по 12. Можно попробовать 62,5 кг/)).toBeTruthy();
  expect(screen.getByText('Остаться: 60 кг')).toBeTruthy();
});

test('how hard to go is explained in the first three workouts only', async () => {
  const id = workout.exercises[0].exercise_id;
  const effort = /оставляй 1–2 повтора в запасе/;
  localStorage.setItem('trainy.effort', JSON.stringify({ [id]: [1, 2, 11] }));
  await open();
  expect(screen.getByText(effort)).toBeTruthy(); // this very workout is one of the three

  cleanup();
  localStorage.setItem('trainy.effort', JSON.stringify({ [id]: [1, 2, 3] }));
  await open();
  expect(screen.queryByText(effort)).toBeNull();
  expect(screen.getByText(/Это минимум, можно больше/)).toBeTruthy();
});

test('under a bar no one is told to go to failure alone', async () => {
  Object.assign(workout.exercises[0], {
    needs_spotter: true,
    sets: [set(31, 11), set(32, 10)],
    planned: structuredClone(ROWS).slice(2),
  });
  await open();

  expect(screen.getByText(/Если никто не страхует, оставь 1 повтор в запасе/)).toBeTruthy();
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
  expect(rows()).toEqual(['60 кг × 10+']);
});
