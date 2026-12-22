// @vitest-environment jsdom
import { cleanup, render, screen, within } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { SummaryScreen } from './screens/SummaryScreen';
import { WORKOUT } from './testData';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const set = (id: number, reps: number) => ({
  id,
  type: 'work',
  weight: 60,
  reps,
  reps_in_reserve: null,
  note: null,
  record: null,
});

function serve(changes: object[]) {
  const exercise = {
    ...WORKOUT.exercises[0],
    sets: [set(1, 11), set(2, 9)],
    recent: [{ workout_id: 5, performed_on: '2026-12-08', sets: [set(7, 10), set(8, 9)] }],
  };
  vi.stubGlobal(
    'fetch',
    vi.fn((url: string) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            `${url}`.includes('progress-changes') ? changes : { ...WORKOUT, exercises: [exercise] },
          ),
        ),
      ),
    ),
  );
}

test('every change of progress says whether it is better or worse', async () => {
  serve([
    { exercise_id: 1, name: 'Бицепс', before: 'decline', after: 'plateau' },
    { exercise_id: 2, name: 'Жим', before: 'slow', after: 'plateau' },
    { exercise_id: 3, name: 'Тяга', before: 'low_data', after: 'growing' },
  ]);
  render(<SummaryScreen id={11} onClose={() => undefined} />);

  const line = async (name: string) =>
    within((await screen.findByText(name)).closest('li') as HTMLElement);
  (await line('Бицепс')).getByRole('img', { name: 'Стало лучше' });
  (await line('Жим')).getByRole('img', { name: 'Немного просело' });
  const first = await line('Тяга');
  first.getByText('теперь видно');
  expect(first.queryByRole('img', { name: 'Стало лучше' })).toBeNull();
});

test('the sets are rows and the praise stands under them', async () => {
  serve([]);
  render(<SummaryScreen id={11} onClose={() => undefined} />);

  const praise = await screen.findByText(/^Молодец! Всего 20 повторений/);
  const rows = [...document.querySelectorAll('.done-sets li')];
  expect(rows.map((row) => row.textContent)).toEqual(['160 кг × 11', '260 кг × 9']);
  const after = rows[1].compareDocumentPosition(praise) & Node.DOCUMENT_POSITION_FOLLOWING;
  expect(after).toBeTruthy();
});
