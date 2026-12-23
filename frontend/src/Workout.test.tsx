// @vitest-environment jsdom
import { subscribe } from './notify';
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { addSet, type Workout } from './api/client';
import { formatClock } from './format';
import { clockOffset, restLeft } from './screens/rest';
import { WorkoutScreen } from './screens/WorkoutScreen';
import { COACH, SETTINGS, WORKOUT } from './testData';

const requests: { method: string; url: string; body: Record<string, unknown> }[] = [];
let workout: Workout;
let coach: object;
let experience: string | null;
const onOpenExercise = vi.fn();
const onOpenHistory = vi.fn();

beforeEach(() => {
  requests.length = 0;
  workout = { ...structuredClone(WORKOUT), source: 'program' };
  localStorage.clear();
  coach = COACH;
  experience = null;
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    const method = init.method ?? 'GET';
    const body = init.body ? JSON.parse(init.body as string) : undefined;
    requests.push({ method, url, body });
    const respond = (data: unknown) => Promise.resolve(new Response(JSON.stringify(data)));
    if (url === '/api/settings') return respond(SETTINGS);
    if (url === '/api/coach-settings') return respond(coach);
    if (url === '/api/profile') return respond({ experience });
    if (method === 'POST' && url.endsWith('/sets')) {
      const item = workout.exercises[0];
      item.sets.push({ id: 31, note: null, record: null, reps_in_reserve: null, ...body });
      item.planned = item.planned.slice(1);
    }
    return respond(workout);
  });
});

afterEach(() => {
  // A test that failed with a fake clock must not take the next ones with it.
  vi.useRealTimers();
  cleanup();
  vi.unstubAllGlobals();
});

function renderScreen() {
  render(
    <WorkoutScreen
      id={11}
      version={0}
      onPick={() => undefined}
      onOpenExercise={onOpenExercise}
      onOpenHistory={onOpenHistory}
      onFinished={() => undefined}
      onDeleted={() => undefined}
    />,
  );
  return screen.findByText('Жим штанги лёжа');
}

const inReserve = (label: string) =>
  within(document.querySelector<HTMLElement>('.reserve')!).getByText(label);

const posted = () => requests.filter((r) => r.method === 'POST');

test('records the filled in set with one tap', async () => {
  await renderScreen();
  expect(screen.getByText('сиденье на 4')).toBeTruthy();

  fireEvent.click(screen.getByLabelText('Записать подход 1'));

  expect(await screen.findByText('40 кг × 10')).toBeTruthy();
  expect(posted()[0].url).toBe('/api/workouts/11/exercises/21/sets');
  expect(posted()[0].body).toMatchObject({ type: 'work', weight: 40, reps: 10, rest: true });
  // Not marking the reserve is fine.
  expect(posted()[0].body).toMatchObject({ reps_in_reserve: null });
});

test('a planned warm-up set is recorded as a warm-up', async () => {
  workout.exercises[0].planned = [
    { weight: 20, reps: 8, type: 'warmup', open_to: null },
    { weight: 40, reps: 10, type: 'work', open_to: null },
  ];
  await renderScreen();
  expect(screen.getByText('Разминка')).toBeTruthy();
  fireEvent.click(screen.getByLabelText('Записать подход 1'));

  await vi.waitFor(() => expect(posted()).toHaveLength(1));
  expect(posted()[0].body).toMatchObject({ type: 'warmup', weight: 20, reps: 8 });
});

test('sends what the user changed, with the type and the reserve', async () => {
  await renderScreen();
  fireEvent.change(screen.getByLabelText('Вес, кг'), { target: { value: '42,5' } });
  fireEvent.click(screen.getByLabelText('Больше: Повторения'));
  fireEvent.click(inReserve('2'));
  fireEvent.click(screen.getByText('Обычный'));
  fireEvent.click(screen.getByText('Отказ'));
  fireEvent.click(screen.getByLabelText('Записать подход 1'));

  await vi.waitFor(() => expect(posted()).toHaveLength(1));
  expect(posted()[0].body).toMatchObject({ type: 'failure', weight: 42.5, reps: 11 });
});

test('keeps the reserve chosen before the set is recorded', async () => {
  await renderScreen();
  fireEvent.click(inReserve('3'));
  fireEvent.click(screen.getByLabelText('Записать подход 1'));

  await vi.waitFor(() => expect(posted()).toHaveLength(1));
  expect(posted()[0].body).toMatchObject({ reps_in_reserve: 3 });
});

test('nothing left makes the set a maximum one, and another answer takes it back', async () => {
  await renderScreen();
  fireEvent.click(inReserve('0'));
  expect(screen.getByText('Отказ')).toBeTruthy();

  fireEvent.click(inReserve('2'));
  expect(screen.getByText('Обычный')).toBeTruthy();

  fireEvent.click(inReserve('0'));
  fireEvent.click(screen.getByLabelText('Записать подход 1'));
  await vi.waitFor(() => expect(posted()).toHaveLength(1));
  expect(posted()[0].body).toMatchObject({ type: 'failure', reps_in_reserve: null });
});

test('shows a set at once, before the server answers', async () => {
  await renderScreen();
  vi.stubGlobal('fetch', () => new Promise(() => undefined));
  fireEvent.click(screen.getByLabelText('Записать подход 1'));

  expect(screen.getByText('40 кг × 10')).toBeTruthy();
  // The next set is ready to be recorded without waiting.
  expect(screen.getByLabelText('Записать подход 2')).toBeTruthy();
});

test('repeats a failed send with the same key', async () => {
  const keys: string[] = [];
  vi.stubGlobal('fetch', (_: string, init: RequestInit) => {
    keys.push(JSON.parse(init.body as string).client_key);
    if (keys.length < 3) return Promise.reject(new TypeError('offline'));
    return Promise.resolve(new Response(JSON.stringify(WORKOUT)));
  });
  const set = {
    client_key: 'abcdefgh',
    type: 'work',
    weight: 40,
    reps: 10,
    rest: true,
    timed: false,
  } as const;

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
  item.adjustment = { rule: 'adjust', code: 'offer_more', weight: 42.5, params: { step: '2.5' } };
  await renderScreen();
  expect(screen.getByText('Оставить 40 кг')).toBeTruthy();

  fireEvent.click(screen.getByText('Взять 42,5 кг'));

  const weights = screen.getAllByLabelText<HTMLInputElement>('Вес, кг');
  expect(weights.map((input) => input.value)).toEqual(weights.map(() => '42,5'));
  expect(screen.getByText('Взять 42,5 кг').getAttribute('aria-pressed')).toBe('true');
});

test('offers a careful and a bold weight before the first set', async () => {
  const item = workout.exercises[0];
  item.suggestion = {
    weight: 40,
    previous_weight: 37.5,
    next_weight: null,
    reps_low: 8,
    reps_high: 12,
    sets: 3,
    scheme: 'straight',
    lead_ins: [],
    reasons: [{ rule: 'double_progression', code: 'top_reached', weight: 40, params: {} }],
    flags: [],
    options: [{ choice: 'bold', weight: 45, reps_high: null }],
    main: 'top_reached',
    would_be: null,
    limit: null,
    targets: null,
  };
  await renderScreen();
  const weight = screen.getByLabelText<HTMLInputElement>('Вес, кг');

  fireEvent.click(screen.getByText('Смело: 45 кг'));
  expect(weight.value).toBe('45');
  fireEvent.click(screen.getByText('Осторожно: 40 кг'));
  expect(weight.value).toBe('40');
});

test('brings the usual range back once more weight is taken', async () => {
  const item = workout.exercises[0];
  item.suggestion = {
    weight: 40,
    previous_weight: 40,
    next_weight: null,
    reps_low: 8,
    reps_high: 15,
    sets: 3,
    scheme: 'straight',
    lead_ins: [],
    reasons: [{ rule: 'double_progression', code: 'more_reps', weight: 40, params: {} }],
    flags: [],
    options: [{ choice: 'weight', weight: 45, reps_high: 12 }],
    main: 'more_reps',
    would_be: null,
    limit: null,
    targets: null,
  };
  item.planned = item.planned.map((set) => ({ ...set, weight: 40, reps: 12 }));
  await renderScreen();

  fireEvent.click(screen.getByText('Больше веса: 45 кг'));

  expect(screen.getByText('45 кг × 8–12')).toBeTruthy();
  expect(screen.getByText('Берём вес побольше: снова 8–12 повторений.')).toBeTruthy();
  expect(screen.getByLabelText<HTMLInputElement>('Повторения').value).toBe('8');
});

test('keeps last reps until another weight is taken, then starts from the bottom', async () => {
  const item = workout.exercises[0];
  item.adjustment = { rule: 'adjust', code: 'offer_more', weight: 42.5, params: {} };
  item.planned = item.planned.map((set) => ({ ...set, weight: 40, reps: 11 }));
  await renderScreen();
  const reps = screen.getByLabelText<HTMLInputElement>('Повторения');
  expect(reps.value).toBe('11');

  fireEvent.click(screen.getByText('Взять 42,5 кг'));

  expect(reps.value).toBe(`${item.plan!.reps_low}`);
});

test('offers the usual weight or one counted from a set far heavier than usual', async () => {
  const item = workout.exercises[0];
  item.suggestion = {
    weight: 120,
    previous_weight: 140,
    next_weight: null,
    reps_low: 8,
    reps_high: 12,
    sets: 3,
    scheme: 'straight',
    lead_ins: [],
    reasons: [
      {
        rule: 'failure',
        code: 'off_range',
        weight: 120,
        params: { heavy: '140', reps: '3', usual: '120' },
      },
    ],
    flags: [],
    options: [{ choice: 'strength', weight: 130, reps_high: null }],
    main: 'off_range',
    would_be: null,
    limit: null,
    targets: null,
  };
  item.planned = item.planned.map((set) => ({ ...set, weight: 120 }));
  await renderScreen();

  expect(
    screen.getByText(/рабочий вес был 120 кг, возьмём его за основу: 140 кг × 3/),
  ).toBeTruthy();
  fireEvent.click(screen.getByText('По силе: 130 кг'));
  expect(screen.getByLabelText<HTMLInputElement>('Вес, кг').value).toBe('130');
  expect(screen.getByText('От привычного: 120 кг')).toBeTruthy();
});

test('offers the weight a limit held back and a longer rest after a sharp drop', async () => {
  const item = workout.exercises[0];
  item.suggestion = {
    weight: 40,
    previous_weight: 40,
    next_weight: null,
    reps_low: 8,
    reps_high: 12,
    sets: 3,
    scheme: 'straight',
    lead_ins: [],
    reasons: [{ rule: 'reserve', code: 'limit_reached', weight: 40, params: {} }],
    flags: [],
    options: [],
    main: 'limit_reached',
    would_be: 42.5,
    limit: 'limit_reached',
    targets: null,
  };
  item.adjustment = {
    rule: 'adjust',
    code: 'rest_more',
    weight: 40,
    params: { first: '12', reps: '8', extra: '60' },
  };
  await renderScreen();

  expect(screen.getByText('Повторы упали с 12 до 8. Отдохни подольше: +60 с.')).toBeTruthy();
  fireEvent.click(screen.getByText('Взять 42,5 кг'));
  expect(screen.getByLabelText<HTMLInputElement>('Вес, кг').value).toBe('42,5');
  fireEvent.click(screen.getByRole('button', { name: '+60 с' }));
  expect(screen.queryByRole('button', { name: '+60 с' })).toBeNull();
});

test('a few repetitions after a drop offer lighter weights and never change the weight', async () => {
  workout.exercises[0].adjustment = {
    rule: 'adjust',
    code: 'rest_more',
    weight: 40,
    params: { first: '8', reps: '3', extra: '60', lighter: '37.5', lighter2: '35' },
  };
  await renderScreen();

  expect(screen.getByLabelText<HTMLInputElement>('Вес, кг').value).toBe('40');
  expect(screen.getByRole('button', { name: 'Оставить 40 кг' })).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Взять 37,5 кг' })).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Взять 35 кг' }));
  expect(screen.getByLabelText<HTMLInputElement>('Вес, кг').value).toBe('35');
  fireEvent.click(screen.getByRole('button', { name: '+60 с' }));
  expect(screen.queryByRole('button', { name: '+60 с' })).toBeNull();
  expect(screen.getByText('Добавлено: +60 с к отдыху')).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Оставить 40 кг' })).toBeTruthy();
});

test('a deleted set leaves the screen at once and gives its number back', async () => {
  await renderScreen();
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    const item = workout.exercises[0];
    if (init.method === 'POST' && url.endsWith('/sets')) {
      const body = JSON.parse(init.body as string);
      item.sets = [{ id: 31, note: null, record: null, ...body }];
      item.planned = WORKOUT.exercises[0].planned.slice(1);
    }
    if (init.method === 'DELETE') {
      item.sets = [];
      item.planned = WORKOUT.exercises[0].planned;
    }
    return Promise.resolve(new Response(JSON.stringify(workout)));
  });

  fireEvent.click(screen.getByLabelText('Записать подход 1'));
  expect(await screen.findByLabelText('Записать подход 2')).toBeTruthy();
  fireEvent.click(screen.getByText('40 кг × 10'));
  fireEvent.click(screen.getByText('Удалить подход'));

  expect(await screen.findByLabelText('Записать подход 1')).toBeTruthy();
  expect(screen.queryByText('40 кг × 10')).toBeNull();
});

const rowTexts = () =>
  [...document.querySelectorAll('.left-row > span:last-child')].map((row) => row.textContent);

test('names the sets that come after the current one', async () => {
  await renderScreen();
  expect(screen.getByText('Осталось подходов: 1')).toBeTruthy();
  expect(rowTexts()).toEqual(['40 кг × 9']);
});

test('brings a deleted set back among those to do', async () => {
  await renderScreen();
  fireEvent.click(screen.getByText('Подход'));
  workout.exercises[0].sets = [];
  fireEvent.click(screen.getByLabelText('Записать подход 1'));
  expect(await screen.findByText('Осталось подходов: 1')).toBeTruthy();
  vi.stubGlobal('fetch', () => {
    workout.exercises[0].sets = [];
    workout.exercises[0].planned = WORKOUT.exercises[0].planned;
    return Promise.resolve(new Response(JSON.stringify(workout)));
  });

  fireEvent.click(screen.getByText('40 кг × 10', { selector: '.sets *' }));
  fireEvent.click(screen.getByText('Удалить подход'));

  expect(await screen.findByText('Осталось подходов: 2')).toBeTruthy();
  expect(screen.getByLabelText('Записать подход 1')).toBeTruthy();
});

test('folds the set being filled in while a recorded one is corrected', async () => {
  workout.exercises[0].sets = [
    { id: 31, type: 'work', weight: 37.5, reps: 9, reps_in_reserve: 2, note: null, record: null },
  ] as Workout['exercises'][0]['sets'];
  await renderScreen();
  fireEvent.change(screen.getByLabelText('Вес, кг'), { target: { value: '45' } });

  fireEvent.click(screen.getByText('37,5 кг × 9'));
  expect(screen.queryByLabelText(/Записать подход/)).toBeNull();

  fireEvent.click(screen.getByText('Отмена'));
  // The same set is open again, with what was typed into it.
  expect(screen.getByLabelText('Записать подход 2')).toBeTruthy();
  expect(screen.getByLabelText<HTMLInputElement>('Вес, кг').value).toBe('45');
});

test('adds a set and takes it away again', async () => {
  await renderScreen();
  fireEvent.click(screen.getByText('Подход'));
  expect(rowTexts()).toHaveLength(2);
  const seen: string[] = [];
  const stop = subscribe((notice) => seen.push(notice));
  fireEvent.click(screen.getByLabelText('Убрать подход'));
  expect(rowTexts()).toHaveLength(1);
  // The screen says so, as it does for every removal.
  expect(seen).toEqual(['setRemoved']);
  stop();
});

test('taking a planned set away keeps the numbers of the others', async () => {
  workout.exercises[0].planned = [
    { weight: 40, reps: 8, type: 'work', open_to: null },
    { weight: 40, reps: 9, type: 'work', open_to: null },
    { weight: 40, reps: 10, type: 'work', open_to: null },
  ];
  await renderScreen();
  expect(rowTexts()).toEqual(['40 кг × 9', '40 кг × 10']);

  fireEvent.click(screen.getByLabelText('Убрать подход'));

  // The first one is gone; the others did not move up the plan.
  expect(screen.getByLabelText<HTMLInputElement>('Повторения').value).toBe('9');
  expect(rowTexts()).toEqual(['40 кг × 10']);
});

const PLANNED = [
  { weight: 30, reps: 8, type: 'warmup', open_to: null },
  { weight: 45, reps: 4, type: 'warmup', open_to: null },
  { weight: 60, reps: 12, type: 'work', open_to: null },
  { weight: 60, reps: 12, type: 'work', open_to: null },
] as Workout['exercises'][0]['planned'];

test('a set added after taking the warm-ups away is a working set, not a warm-up', async () => {
  workout.exercises[0].planned = PLANNED;
  await renderScreen();
  // The first row is the current one; the next warm-up and the two working sets are below.
  fireEvent.click(screen.getByLabelText('Убрать подход'));
  // A warm-up asks first; only today takes the row away at once.
  fireEvent.click(screen.getByText('Убрать только сегодня'));
  fireEvent.click(screen.getByText('Подход'));

  expect(rowTexts()).toEqual(['60 кг × 12', '60 кг × 12', '60 кг × 12']);
  // None of the rows below is marked as a warm-up.
  const marks = [...document.querySelectorAll('.left .set-type')].map((mark) => mark.textContent);
  expect(marks).toEqual(['2', '3', '4']);
});

test('tapping a future set offers to take it away', async () => {
  workout.exercises[0].planned = PLANNED;
  await renderScreen();
  expect(rowTexts()).toEqual(['45 кг × 4', '60 кг × 12', '60 кг × 12']);
  const before = document.querySelectorAll('.left-row').length;

  fireEvent.click(document.querySelectorAll('.left-row')[1]);
  const taken = [...document.querySelectorAll('.left li .drop')];
  expect(taken).toHaveLength(1);
  fireEvent.click(taken[0]);

  expect(document.querySelectorAll('.left-row')).toHaveLength(before - 1);
  expect(rowTexts()).toEqual(['45 кг × 4', '60 кг × 12']);
});

test('future sets are moved by holding one and dragging it', async () => {
  workout.exercises[0].planned = PLANNED;
  await renderScreen();
  const rows = [...document.querySelectorAll<HTMLElement>('.left-list > li')];
  rows.forEach((row, index) => {
    Object.defineProperty(row, 'offsetTop', { value: index * 50 });
    Object.defineProperty(row, 'offsetHeight', { value: 50 });
  });
  vi.useFakeTimers();

  fireEvent.pointerDown(rows[2].querySelector('button')!, { button: 0, clientX: 0, clientY: 125 });
  act(() => vi.advanceTimersByTime(400));
  fireEvent.pointerMove(window, { clientX: 0, clientY: 20 });
  fireEvent.pointerUp(window);
  act(() => vi.advanceTimersByTime(1000));
  vi.useRealTimers();

  // The last one is first now; each keeps its own numbers.
  expect(rowTexts()).toEqual(['60 кг × 12', '45 кг × 4', '60 кг × 12']);
});

test('moves an exercise that is held and dragged in the list', async () => {
  workout.exercises.push({ ...workout.exercises[0], id: 22, name: 'Тяга' });
  await renderScreen();
  fireEvent.click(screen.getByText(/Упражнение 1 из 2/));
  const rows = [...document.querySelectorAll<HTMLElement>('.order > li')];
  // jsdom has no layout: every row is 50 pixels high, one under another.
  rows.forEach((row, index) => {
    Object.defineProperty(row, 'offsetTop', { value: index * 50 });
    Object.defineProperty(row, 'offsetHeight', { value: 50 });
  });
  vi.useFakeTimers();

  fireEvent.pointerDown(rows[1].querySelector('strong')!, { button: 0, clientX: 0, clientY: 75 });
  act(() => vi.advanceTimersByTime(400));
  fireEvent.pointerMove(window, { clientX: 0, clientY: 10 });
  fireEvent.pointerUp(window);
  act(() => vi.advanceTimersByTime(1000));
  vi.useRealTimers();

  const names = [...document.querySelectorAll('.order strong')].map((name) => name.textContent);
  expect(names).toEqual(['Тяга', 'Жим штанги лёжа']);
});

test('moves a recorded set that is held and dragged', async () => {
  workout.exercises[0].sets = [12, 8].map((reps, index) => ({
    id: 31 + index,
    type: 'work',
    weight: 40,
    reps,
    reps_in_reserve: null,
    note: null,
    record: null,
  })) as Workout['exercises'][0]['sets'];
  await renderScreen();
  const rows = [...document.querySelectorAll<HTMLElement>('.sets > li')];
  rows.forEach((row, index) => {
    Object.defineProperty(row, 'offsetTop', { value: index * 50 });
    Object.defineProperty(row, 'offsetHeight', { value: 50 });
  });
  vi.useFakeTimers();

  fireEvent.pointerDown(rows[1].querySelector('button')!, { button: 0, clientX: 0, clientY: 75 });
  act(() => vi.advanceTimersByTime(400));
  fireEvent.pointerMove(window, { clientX: 0, clientY: 10 });
  fireEvent.pointerUp(window);
  act(() => vi.advanceTimersByTime(1000));
  vi.useRealTimers();

  const shown = [...document.querySelectorAll('.sets > li')].map((row) => row.textContent);
  expect(shown).toEqual(['140 кг × 8', '240 кг × 12']);
  await vi.waitFor(() =>
    expect(requests.find((r) => r.method === 'PUT')).toMatchObject({
      url: '/api/workouts/11/exercises/21/sets/order',
      body: { ids: [32, 31] },
    }),
  );
});

test('a short workout with a set or two asks whether to keep it', async () => {
  // Started five minutes before the server time of the test data.
  workout.exercises[0].sets = [
    {
      id: 30,
      client_key: null,
      type: 'work',
      weight: 40,
      reps: 10,
      distance_km: null,
      timed: false,
      reps_in_reserve: null,
      note: null,
      record: null,
    },
  ];
  await renderScreen();
  fireEvent.click(screen.getByText('Завершить'));
  expect(screen.getByText('Короткая тренировка')).toBeTruthy();
  fireEvent.click(screen.getByText('Удалить'));

  await vi.waitFor(() =>
    expect(requests.some((r) => r.method === 'DELETE' && r.url === '/api/workouts/11')).toBe(true),
  );
});

test('a workout without a single set is not finished quietly', async () => {
  workout.exercises[0].sets = [];
  await renderScreen();
  fireEvent.click(screen.getByText('Завершить'));
  expect(screen.getByText('Нет ни одного подхода')).toBeTruthy();
  expect(requests.some((r) => r.url.endsWith('/finish'))).toBe(false);
  fireEvent.click(screen.getByText('Удалить'));

  await vi.waitFor(() => expect(requests.some((r) => r.url.endsWith('/finish'))).toBe(true));
});

test('the technique and the history open from under the exercise name', async () => {
  await renderScreen();
  fireEvent.click(screen.getAllByRole('button', { name: 'Упражнение' })[0]);
  fireEvent.click(screen.getAllByRole('button', { name: 'История' })[0]);

  expect(onOpenExercise).toHaveBeenCalledWith(workout.exercises[0].exercise_id);
  expect(onOpenHistory).toHaveBeenCalledWith(workout.exercises[0].exercise_id);
});

test('hides the question about the reserve from a beginner', async () => {
  experience = 'beginner';
  await renderScreen();
  await vi.waitFor(() => expect(requests.some((r) => r.url === '/api/profile')).toBe(true));
  await act(() => Promise.resolve());

  expect(document.querySelector('.reserve')).toBeNull();
});

test('asks a beginner who wants to mark it', async () => {
  experience = 'beginner';
  coach = { ...COACH, reserve_mode: 'always' };
  await renderScreen();

  expect(await screen.findByText('Ещё мог:')).toBeTruthy();
});

test('keeps the screen awake and asks again after coming back', async () => {
  const release = vi.fn(() => Promise.resolve());
  const request = vi.fn(() => Promise.resolve({ release }));
  Object.defineProperty(navigator, 'wakeLock', { value: { request }, configurable: true });
  await renderScreen();

  await vi.waitFor(() => expect(request).toHaveBeenCalledWith('screen'));
  fireEvent(document, new Event('visibilitychange'));
  expect(request).toHaveBeenCalledTimes(2);
  cleanup();
  await vi.waitFor(() => expect(release).toHaveBeenCalled());
  Reflect.deleteProperty(navigator, 'wakeLock');
});

test('shows how to do it and leads a beginner to the working weight', async () => {
  experience = 'beginner';
  Object.assign(workout.exercises[0], {
    probing: true,
    how_to: ['Сведи лопатки'],
    how_to_open: true,
    adjustment: { rule: 'adjust', code: 'probe_up', weight: 30, params: { from: '20' } },
  });
  await renderScreen();

  expect(screen.getByText(/Технику и анимацию смотри/)).toBeTruthy();
  expect(screen.getByText(/Легко пошло. Попробуй тяжелее: 30 кг/)).toBeTruthy();
  // Asked even from a beginner while the weight is being looked for.
  expect(screen.getByText('Ещё мог:')).toBeTruthy();
  expect(screen.getByText('Оставить 20 кг')).toBeTruthy();
  fireEvent.click(screen.getByText('Взять 30 кг'));
  fireEvent.click(screen.getByLabelText('Записать подход 1'));
  expect(await screen.findByText(/^30 кг ×/)).toBeTruthy();
});

test('a pair turns the page after a set and back', async () => {
  const [first] = workout.exercises;
  workout.exercises = [
    { ...first, superset: { position: 1, partner_id: 22, heavy_warning: false } },
    {
      ...structuredClone(first),
      id: 22,
      exercise_id: 8,
      name: 'Тяга штанги в наклоне',
      superset: { position: 2, partner_id: 21, heavy_warning: false },
    },
  ];
  await renderScreen();
  const shown = (name: string) => !screen.getByLabelText(name).closest('[hidden]');
  expect(screen.getByText('Суперсет · 1 из 2')).toBeTruthy();
  expect(screen.getByText('Дальше: Тяга штанги в наклоне, 40 кг × 10')).toBeTruthy();

  fireEvent.click(
    within(screen.getByLabelText('Жим штанги лёжа')).getByLabelText('Записать подход 1'),
  );
  await vi.waitFor(() => expect(shown('Тяга штанги в наклоне')).toBe(true));
  expect(shown('Жим штанги лёжа')).toBe(false);

  fireEvent.click(
    within(screen.getByLabelText('Тяга штанги в наклоне')).getByLabelText('Записать подход 1'),
  );
  await vi.waitFor(() => expect(shown('Жим штанги лёжа')).toBe(true));
});

const menu = () => fireEvent.click(screen.getByRole('button', { name: 'Ещё' }));

test('keeps three actions under the set and the rest behind "more"', async () => {
  await renderScreen();
  const tools = document.querySelector('.tools')!;
  expect([...tools.querySelectorAll('button')].map((b) => b.textContent)).toEqual([
    'Подход',
    'Болит',
    'Ещё',
  ]);
  expect(screen.queryByText('Пропустить упражнение')).toBeNull();

  menu();
  fireEvent.click(screen.getByText('Шаг: 2,5 кг'));
  expect(screen.getByRole('dialog', { name: 'Шаг веса' })).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Закрыть' }));

  menu();
  fireEvent.click(screen.getByText('Заменить упражнение'));
  expect(await screen.findByRole('dialog', { name: 'Почему меняем?' })).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Закрыть' }));

  menu();
  fireEvent.click(screen.getByText('Пропустить упражнение'));
  // The reason is asked first and can be skipped.
  expect(await screen.findByRole('dialog', { name: 'Почему пропускаем?' })).toBeTruthy();
  fireEvent.click(screen.getByText('Без причины'));
  await vi.waitFor(() => expect(requests.some((r) => r.method === 'DELETE')).toBe(true));
});

test('a skip after a recorded set keeps the set', async () => {
  workout.exercises[0].sets = [
    { id: 31, type: 'work', weight: 40, reps: 9, reps_in_reserve: 2, note: null, record: null },
  ] as Workout['exercises'][0]['sets'];
  await renderScreen();
  menu();
  fireEvent.click(screen.getByText('Пропустить упражнение'));
  fireEvent.click(await screen.findByText('Без причины'));
  await vi.waitFor(() => expect(posted().some((r) => r.url.endsWith('/21/stop'))).toBe(true));
  expect(requests.some((r) => r.method === 'DELETE')).toBe(false);
});

test('a hard day: the reason, then the program offers, the person confirms', async () => {
  await renderScreen();
  menu();
  fireEvent.click(screen.getByText('Пропустить упражнение'));
  expect(await screen.findByRole('dialog', { name: 'Почему пропускаем?' })).toBeTruthy();
  fireEvent.click(screen.getByText('Нет времени'));
  fireEvent.click(await screen.findByText('Оставить как есть'));
  await vi.waitFor(() =>
    expect(requests.some((r) => r.method === 'PUT' && r.url.endsWith('/hardship'))).toBe(true),
  );
});

test('finishing becomes the main action once the plan is done', async () => {
  await renderScreen();
  expect(screen.getByRole('button', { name: 'Завершить' }).className).toBe('secondary');
  fireEvent.click(screen.getByLabelText('Записать подход 1'));
  await screen.findByLabelText('Записать подход 2');
  fireEvent.click(screen.getByLabelText('Записать подход 2'));
  expect(await screen.findByRole('button', { name: 'Готово, завершить' })).toBeTruthy();
});

test('folds the feeling into one row where it was asked', async () => {
  await renderScreen();
  workout.feeling = 2;
  fireEvent.click(screen.getByRole('button', { name: '😕' }));
  expect(await screen.findByText(/Самочувствие: 😕 · Понял. Сегодня держим веса/)).toBeTruthy();
});

test('leaving the hard-day sheet without choosing changes nothing', async () => {
  await renderScreen();
  menu();
  fireEvent.click(screen.getByText('Пропустить упражнение'));
  fireEvent.click(await screen.findByText('Нет сил'));
  fireEvent.click(screen.getByRole('button', { name: 'Закрыть' }));
  expect(requests.some((r) => r.method === 'PUT' && r.url.endsWith('/hardship'))).toBe(false);
});

test('a free workout asks why too, and "no reason" removes it', async () => {
  workout.source = 'empty';
  await renderScreen();
  menu();
  fireEvent.click(screen.getByText('Убрать упражнение'));
  expect(await screen.findByRole('dialog', { name: 'Почему убираем?' })).toBeTruthy();
  fireEvent.click(screen.getByText('Без причины'));
  await vi.waitFor(() => expect(requests.some((r) => r.method === 'DELETE')).toBe(true));
});

test('"something hurts" opens the pain questions', async () => {
  await renderScreen();
  menu();
  fireEvent.click(screen.getByText('Пропустить упражнение'));
  fireEvent.click(await screen.findByText('Что-то болит'));
  expect(await screen.findByRole('dialog', { name: 'Что беспокоит?' })).toBeTruthy();
});

test('a heavy empty bar offers only dumbbell lifts, and replaces the exercise with the chosen one', async () => {
  workout.exercises[0].suggestion = {
    weight: 20,
    previous_weight: null,
    next_weight: null,
    reps_low: 8,
    reps_high: 12,
    sets: 3,
    scheme: 'straight',
    lead_ins: [],
    reasons: [{ rule: 'adjust', code: 'first_time_light', weight: 20, params: {} }],
    flags: [],
    options: [],
    main: 'first_time_light',
    would_be: null,
    limit: null,
    targets: null,
  };
  const fetchBefore = globalThis.fetch;
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    if (url.includes('/replacements')) {
      requests.push({ method: 'GET', url, body: {} });
      return Promise.resolve(
        new Response(
          JSON.stringify([{ id: 9, name: 'Жим гантелей лёжа', is_done: false, image: null }]),
        ),
      );
    }
    return fetchBefore(url, init);
  });
  await renderScreen();

  fireEvent.click(await screen.findByText('Даже гриф тяжёл? Взять гантели'));
  fireEvent.click(await screen.findByText('Жим гантелей лёжа'));

  expect(requests.some((r) => r.url.endsWith('/replacements?equipment=dumbbell'))).toBe(true);
  await waitFor(() =>
    expect(posted().find((r) => r.url.endsWith('/replace'))?.body).toMatchObject({
      exercise_id: 9,
    }),
  );
});

test('offers more rest before the last set when all sets are done, and remembers the answer', async () => {
  workout.exercises[0].planned = [];
  workout.exercises[0].sets = [
    {
      id: 30,
      client_key: null,
      type: 'work',
      weight: 40,
      reps: 9,
      reps_in_reserve: null,
      note: null,
      distance_km: null,
      timed: false,
      record: null,
    },
  ];
  workout.exercises[0].offer_last_set_rest = true;
  await renderScreen();

  fireEvent.click(await screen.findByText('Добавить'));

  await waitFor(() =>
    expect(
      requests.find((r) => r.method === 'PUT' && r.url === '/api/coach-settings')?.body,
    ).toMatchObject({
      last_set_rest: true,
    }),
  );
  expect(screen.queryByText('Добавить')).toBeNull();
});

test('says no to the offer of more rest and is not asked again', async () => {
  workout.exercises[0].planned = [];
  workout.exercises[0].sets = [
    {
      id: 30,
      client_key: null,
      type: 'work',
      weight: 40,
      reps: 9,
      reps_in_reserve: null,
      note: null,
      distance_km: null,
      timed: false,
      record: null,
    },
  ];
  workout.exercises[0].offer_last_set_rest = true;
  await renderScreen();

  fireEvent.click(await screen.findByText('Не надо'));

  await waitFor(() =>
    expect(
      requests.find((r) => r.method === 'PUT' && r.url === '/api/coach-settings')?.body,
    ).toMatchObject({
      last_set_rest: false,
      last_set_rest_declined: true,
    }),
  );
});

test('removing a warm-up asks what to do; "no warm-up" is sent for the exercise', async () => {
  workout.exercises[0].planned = PLANNED;
  await renderScreen();
  fireEvent.click(screen.getByLabelText('Убрать подход'));
  expect(screen.getByText('Убрать разминку на этом упражнении?')).toBeTruthy();
  fireEvent.click(screen.getByText('Убрать совсем'));
  await waitFor(() =>
    expect(
      requests.some((r) => r.method === 'PUT' && /\/exercises\/\d+\/warmup$/.test(r.url)),
    ).toBe(true),
  );
});
