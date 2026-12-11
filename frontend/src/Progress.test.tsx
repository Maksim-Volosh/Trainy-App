// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { ProgressScreen } from './screens/ProgressScreen';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const result = (weight: number) => ({ weight, reps: 8, more_reps: [], performed_on: '2026-11-02' });
const weeks = [0, 0, 0, 0, 0, 1, 2, 1].map((workouts, i) => ({
  start: `2026-11-0${i + 1}`,
  workouts,
}));

function server(exercises: object[]) {
  vi.stubGlobal('fetch', () => Promise.resolve(new Response(JSON.stringify({ weeks, exercises }))));
}

const row = (id: number, name: string, status: string, from: number | null, to: number) => ({
  exercise_id: id,
  name,
  status,
  before: from === null ? null : result(from),
  after: result(to),
});

test('says how many exercises grow, shows each change and opens its card', async () => {
  server([row(1, 'Жим', 'growing', 40, 45), row(2, 'Присед', 'plateau', 60, 60)]);
  const onOpen = vi.fn();
  render(<ProgressScreen version={0} onOpen={onOpen} onLibrary={vi.fn()} />);

  expect(await screen.findByText(/Растёт упражнений: 1 из 2/)).toBeTruthy();
  expect(screen.getByText('40×8 → 45×8')).toBeTruthy();
  expect(screen.getByText('Похоже на плато')).toBeTruthy();
  fireEvent.change(screen.getByLabelText('Поиск упражнения'), { target: { value: 'при' } });
  expect(screen.queryByText('Жим')).toBeNull();
  fireEvent.click(screen.getByText('Присед'));
  expect(onOpen).toHaveBeenCalledWith(2);
  fireEvent.click(screen.getByRole('button', { name: 'похоже на плато · почему ›' }));
  expect(screen.getByRole('dialog', { name: 'Почему такой вывод' })).toBeTruthy();
});

test('a newcomer is told when the answer will appear', async () => {
  server([row(1, 'Жим', 'low_data', null, 40)]);
  render(<ProgressScreen version={0} onOpen={vi.fn()} onLibrary={vi.fn()} />);

  expect(await screen.findByText(/на двух тренировках/)).toBeTruthy();
  expect(screen.getByText('40×8')).toBeTruthy();
});
