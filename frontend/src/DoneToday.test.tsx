// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { DoneToday } from './screens/DoneToday';
import { today } from './format';
import { WORKOUT } from './testData';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('shows how the finished workout went', async () => {
  const exercise = WORKOUT.exercises[0];
  const finished = {
    ...WORKOUT,
    day_name: 'Грудь',
    performed_on: today(),
    started_at: '2026-12-11T17:44:00Z',
    finished_at: '2026-12-11T19:49:00Z',
    exercises: [
      {
        ...exercise,
        sets: [
          {
            id: 1,
            type: 'work',
            weight: 40,
            reps: 10,
            reps_in_reserve: null,
            note: null,
            record: null,
          },
          {
            id: 2,
            type: 'work',
            weight: 42.5,
            reps: 8,
            reps_in_reserve: null,
            note: null,
            record: { color: 'gold', kinds: ['weight'], form_returned: false },
          },
          {
            id: 3,
            type: 'failure',
            weight: 40,
            reps: 6,
            reps_in_reserve: null,
            note: 'болит плечо на левой руке, сделал только на правую',
            record: null,
          },
        ],
      },
    ],
  };
  vi.stubGlobal(
    'fetch',
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(finished), { status: 200 }))),
  );

  render(<DoneToday id={11} />);

  expect(await screen.findByText('Тренировка сегодня сделана')).toBeTruthy();
  screen.getByRole('heading', { name: 'Грудь' });
  // The length, the exercises and the sets, each with its number.
  expect(screen.getByText('125').nextSibling?.textContent).toBe('Минут');
  expect(screen.getByText('Подходов').previousSibling?.textContent).toBe('3');
  screen.getByText('Рекорды');
  // Every set is a row of its own: its number or letter, then what was done and what was left.
  const rows = [...document.querySelectorAll('.done-sets li')].map((row) => row.textContent);
  expect(rows).toEqual(['140 кг × 10', '242,5 кг × 8', 'О40 кг × 6отказ']);
  // The note is an icon in the row and opens with a tap.
  fireEvent.click(screen.getByRole('button', { name: 'Заметка к подходу' }));
  screen.getByText('болит плечо на левой руке, сделал только на правую');
});

test('names what was skipped on purpose and does not ask why again', async () => {
  const finished = {
    ...WORKOUT,
    exercises: [],
    removed: [{ exercise_id: 9, name: 'Подъём штанги на бицепс', reason: null }],
  };
  vi.stubGlobal(
    'fetch',
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(finished), { status: 200 }))),
  );

  render(<DoneToday id={11} />);

  expect(await screen.findByText('Пропущено')).toBeTruthy();
  screen.getByText('Подъём штанги на бицепс');
  expect(screen.queryByText('Что помешало?')).toBeNull();
});

test('a workout with more repetitions than the last time says so, a worse one says nothing', async () => {
  const exercise = WORKOUT.exercises[0];
  const set = (id: number, reps: number) => ({
    id,
    type: 'work',
    weight: 60,
    reps,
    reps_in_reserve: null,
    note: null,
    record: null,
  });
  const last = { workout_id: 5, performed_on: '2026-12-08', sets: [set(7, 10), set(8, 9)] };
  const serve = (sets: ReturnType<typeof set>[]) =>
    vi.stubGlobal(
      'fetch',
      vi.fn(() =>
        Promise.resolve(
          new Response(
            JSON.stringify({ ...WORKOUT, exercises: [{ ...exercise, sets, recent: [last] }] }),
          ),
        ),
      ),
    );

  serve([set(1, 11), set(2, 9)]);
  render(<DoneToday id={11} />);
  const praise = await screen.findByText(
    'Молодец! Всего 20 повторений, на 1 больше, чем в прошлый раз.',
  );
  // Under all the sets of the exercise.
  const lastRow = [...document.querySelectorAll('.done-sets li')].at(-1)!;
  expect(lastRow.compareDocumentPosition(praise) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  cleanup();

  serve([set(1, 9), set(2, 9)]);
  render(<DoneToday id={11} />);
  await screen.findByRole('heading', { name: WORKOUT.exercises[0].name });
  expect(screen.queryByText(/больше, чем в прошлый раз/)).toBeNull();
});

/** Answers for the finished workout; the changes that were sent are collected. */
function serveFinished(workout: object, changes: object[] = []) {
  const sent: Record<string, unknown>[] = [];
  let current = { ...WORKOUT, ...workout };
  vi.stubGlobal(
    'fetch',
    vi.fn((url: string, init?: RequestInit) => {
      if (init?.method === 'PUT') {
        const body = JSON.parse(init.body as string);
        sent.push(body);
        current = { ...current, ...body };
      }
      const answer = `${url}`.includes('progress-changes')
        ? changes
        : `${url}`.includes('/workouts/')
          ? current
          : null;
      return Promise.resolve(new Response(JSON.stringify(answer)));
    }),
  );
  return sent;
}

test('every change of progress says whether it is better or worse', async () => {
  serveFinished({}, [
    { exercise_id: 1, name: 'Бицепс', before: 'decline', after: 'plateau' },
    { exercise_id: 2, name: 'Присед', before: 'slow', after: 'plateau' },
    { exercise_id: 3, name: 'Тяга', before: 'low_data', after: 'growing' },
  ]);
  render(<DoneToday id={11} />);

  const line = async (name: string) =>
    within((await screen.findByText(name)).closest('li') as HTMLElement);
  (await line('Бицепс')).getByRole('img', { name: 'Стало лучше' });
  (await line('Присед')).getByRole('img', { name: 'Немного просело' });
  const first = await line('Тяга');
  first.getByText('теперь видно');
  expect(first.queryByRole('img', { name: 'Стало лучше' })).toBeNull();
});

test('the note and the answer about an easy day do not lose each other', async () => {
  const sent = serveFinished({ easier_than_usual: true, felt_easier: null, note: null });
  render(<DoneToday id={11} />);

  const note = await screen.findByLabelText('Заметка к тренировке');
  fireEvent.change(note, { target: { value: 'спал мало' } });
  // Both leave before either is answered.
  fireEvent.blur(note);
  fireEvent.click(screen.getByRole('button', { name: 'Да' }));

  await waitFor(() => expect(sent).toHaveLength(2));
  expect(sent[1]).toMatchObject({ note: 'спал мало', felt_easier: 'yes' });
});

test('an answered question is not asked again, a note is there to edit', async () => {
  serveFinished({ easier_than_usual: true, felt_easier: 'no', note: 'спал мало' });
  render(<DoneToday id={11} />);

  const note = (await screen.findByLabelText('Заметка к тренировке')) as HTMLTextAreaElement;
  expect(note.value).toBe('спал мало');
  expect(screen.queryByText('Сегодня было легче обычного?')).toBeNull();
});

test('without a connection the finished workout offers to try again', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(() => Promise.reject(new Error('offline'))),
  );
  render(<DoneToday id={11} />);
  await screen.findByRole('button', { name: 'Повторить' });
});
