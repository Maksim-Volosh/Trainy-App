// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';

import { MuscleWeek, formatVolume } from './screens/MuscleWeek';

const weeks = [
  '2026-10-26',
  '2026-11-02',
  '2026-11-09',
  '2026-11-16',
  '2026-11-23',
  '2026-11-30',
  '2026-12-07',
  '2026-12-14',
];
const trend = (muscle: string, sets: number[], load: number[]) => ({
  muscle: muscle as 'chest',
  sets,
  load,
  sets_change: null,
  load_change: null,
  top: [{ exercise_id: 1, name: 'Жим штанги лёжа', sets: 12 }],
});
const progress = {
  weeks,
  muscles: [
    trend('chest', [4, 4, 4, 4, 6, 6, 6, 12], [900, 900, 900, 900, 1200, 1200, 1200, 3400]),
    trend('biceps', [3, 3, 3, 3, 3, 3, 3, 4], [300, 300, 300, 300, 300, 300, 300, 400]),
    trend('calves', [0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 0, 0]),
  ],
};
const volume = (muscle: string, planned: number | null, target: number | null = null) => ({
  muscle: muscle as 'chest',
  sets: 0,
  planned,
  target,
  sources: [],
});

afterEach(cleanup);

test('shows the sets of the week against the plan, and the volume', () => {
  render(<MuscleWeek progress={progress} volume={[volume('chest', 10), volume('biceps', null)]} />);
  expect(screen.getByText('Эта неделя')).toBeTruthy();
  expect(screen.getByText('12 из 10 подх.')).toBeTruthy();
  expect(screen.getByText(/Объём 3.400 кг/)).toBeTruthy();
  expect(screen.getByText('Объём 400 кг')).toBeTruthy();
  // No plan for biceps: just the number. Calves were not worked.
  expect(screen.getByText('4 подх.')).toBeTruthy();
  expect(screen.getByText(/Без подходов: икры/)).toBeTruthy();
  expect(screen.getByText(/по плану на неделю/)).toBeTruthy();
});

test('shows the start-small hint only to a newcomer, and links the article by its title', () => {
  const { rerender } = render(<MuscleWeek progress={progress} volume={[volume('chest', 10)]} />);
  expect(screen.queryByText(/Начинаешь\?/)).toBeNull();
  expect(screen.queryByRole('button', { name: 'Что такое объём?' })).toBeNull();
  expect(screen.getByRole('button', { name: 'Сколько подходов' })).toBeTruthy();
  rerender(<MuscleWeek progress={progress} volume={[volume('chest', 10)]} newcomer />);
  expect(screen.getByText(/Начинаешь\?/)).toBeTruthy();
});

test('the goal is the plan of the program, an old own target is not used', () => {
  render(<MuscleWeek progress={progress} volume={[volume('chest', 10, 14)]} />);
  expect(screen.getByText('12 из 10 подх.')).toBeTruthy();
});

test('leafs through the weeks and opens the details of a muscle', () => {
  render(<MuscleWeek progress={progress} volume={[volume('chest', 10)]} />);
  fireEvent.click(screen.getByText('Грудь'));
  expect(screen.getByText('Подходы по неделям')).toBeTruthy();
  expect(screen.getByText('Жим штанги лёжа')).toBeTruthy();

  fireEvent.click(screen.getByRole('button', { name: 'Предыдущая неделя' }));
  expect(screen.getByText('Неделя')).toBeTruthy();
  expect(screen.getByText('6 из 10 подх.')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Следующая неделя' }));
  expect(screen.getByText('Эта неделя')).toBeTruthy();
});

test('says so when there is nothing in the week', () => {
  const empty = { weeks, muscles: [trend('chest', Array(8).fill(0), Array(8).fill(0))] };
  render(<MuscleWeek progress={empty} volume={[volume('chest', null)]} />);
  expect(screen.getByText('На этой неделе подходов нет.')).toBeTruthy();
});

test('writes the volume in kilograms', () => {
  expect(formatVolume(950)).toBe('950 кг');
  expect(formatVolume(21200)).toBe('21\u00a0200 кг');
});
