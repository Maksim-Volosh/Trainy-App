// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { addSet, type Workout } from './api/client';
import { formatClock } from './format';
import { clockOffset, restLeft } from './screens/rest';
import { WorkoutScreen } from './screens/WorkoutScreen';
import { SETTINGS, WORKOUT } from './testData';

const requests: { method: string; url: string; body: Record<string, unknown> }[] = [];
let workout: Workout;

beforeEach(() => {
  requests.length = 0;
  workout = structuredClone(WORKOUT);
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    const method = init.method ?? 'GET';
    const body = init.body ? JSON.parse(init.body as string) : undefined;
    requests.push({ method, url, body });
    const respond = (data: unknown) => Promise.resolve(new Response(JSON.stringify(data)));
    if (url === '/api/settings') return respond(SETTINGS);
    if (method === 'POST' && url.endsWith('/sets')) {
      const item = workout.exercises[0];
      item.sets.push({ id: 31, note: null, record: null, reps_in_reserve: null, ...body });
      item.planned = item.planned.slice(1);
    }
    return respond(workout);
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderScreen() {
  render(
    <WorkoutScreen
      id={11}
      version={0}
      onPick={() => undefined}
      onOpenExercise={() => undefined}
      onFinished={() => undefined}
      onDeleted={() => undefined}
    />,
  );
  return screen.findByText('Жим штанги лёжа');
}

const posted = () => requests.filter((r) => r.method === 'POST');

test('records the filled in set with one tap', async () => {
  await renderScreen();
  expect(screen.getByText('сиденье на 4')).toBeTruthy();

  fireEvent.click(screen.getByLabelText('Записать подход 1'));

  expect(await screen.findByText('40 кг × 10')).toBeTruthy();
  expect(posted()[0].url).toBe('/api/workouts/11/exercises/21/sets');
  expect(posted()[0].body).toMatchObject({ type: 'work', weight: 40, reps: 10, rest: true });
  // The reserve can be marked, but does not have to be.
  expect(screen.getByText('4+')).toBeTruthy();
});

test('sends what the user changed and skips the rest before a drop set', async () => {
  await renderScreen();
  const [weight] = screen.getAllByLabelText('Вес, кг');
  fireEvent.change(weight, { target: { value: '42,5' } });
  fireEvent.click(screen.getAllByLabelText('Больше: Повторы')[0]);
  const second = screen.getByLabelText('Тип подхода 2: рабочий');
  fireEvent.click(second);
  fireEvent.click(screen.getByLabelText('Тип подхода 2: разминка'));

  fireEvent.click(screen.getByLabelText('Записать подход 1'));

  await vi.waitFor(() => expect(posted()).toHaveLength(1));
  expect(posted()[0].body).toMatchObject({ weight: 42.5, reps: 11, rest: false });
});

test('repeats a failed send with the same key', async () => {
  const keys: string[] = [];
  vi.stubGlobal('fetch', (_: string, init: RequestInit) => {
    keys.push(JSON.parse(init.body as string).client_key);
    if (keys.length < 3) return Promise.reject(new TypeError('offline'));
    return Promise.resolve(new Response(JSON.stringify(WORKOUT)));
  });
  const set = { client_key: 'abcdefgh', type: 'work', weight: 40, reps: 10, rest: true } as const;

  await addSet(11, 21, set, 0);

  expect(keys).toEqual(['abcdefgh', 'abcdefgh', 'abcdefgh']);
});

test('shows the rest left by the clock of the server and moves it', async () => {
  const serverNow = Date.now() + 60_000;
  workout.server_time = new Date(serverNow).toISOString();
  workout.rest = {
    ends_at: new Date(serverNow + 90_000).toISOString(),
    seconds: 150,
    workout_exercise_id: 21,
  };
  await renderScreen();
  expect(screen.getByRole('timer').textContent).toMatch(/^1:(30|29)$/);

  fireEvent.click(screen.getByText('+15'));

  await vi.waitFor(() => expect(posted().at(-1)?.url).toBe('/api/rest/adjust'));
});

test('counts the rest and the duration', () => {
  const offset = clockOffset('2026-12-10T10:00:10Z', Date.parse('2026-12-10T10:00:00Z'));
  const ends = '2026-12-10T10:01:00Z';
  expect(restLeft(ends, offset, Date.parse('2026-12-10T10:00:00Z'))).toBe(50);
  expect(restLeft(ends, offset, Date.parse('2026-12-10T10:00:55Z'))).toBe(-5);
  expect(formatClock(75)).toBe('1:15');
  expect(formatClock(3665)).toBe('1:01:05');
});

test('puts the offered weight into the sets still to do with one tap', async () => {
  const item = workout.exercises[0];
  item.adjustment = { rule: 'adjust', code: 'offer_more', weight: 42.5, params: {} };
  await renderScreen();

  fireEvent.click(screen.getByText('Взять 42,5 кг'));

  const weights = screen.getAllByLabelText<HTMLInputElement>('Вес, кг');
  expect(weights.map((input) => input.value)).toEqual(weights.map(() => '42,5'));
  expect(screen.queryByText('Взять 42,5 кг')).toBeNull();
});
