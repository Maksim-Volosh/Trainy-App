// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { ExerciseGraph, niceStep, valueOf } from './screens/ExerciseGraph';

const day = (offset: number) => {
  const date = new Date();
  date.setDate(date.getDate() - offset);
  const pad = (n: number) => `${n}`.padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
};
const point = (offset: number, weight: number, id: number | null = offset + 1) => ({
  workout_id: id,
  day: day(offset),
  estimate: weight * 1.3,
  weight,
  volume: weight * 24,
  reps: 24,
  best_by_reps: [
    { reps: 6, weight: weight + 5 },
    { reps: 8, weight },
  ],
  sets: [
    { weight, reps: 8 },
    { weight: weight + 5, reps: 6 },
  ],
  estimate_from: { weight: weight + 5, reps: 6 },
  light_week: false,
  win: null,
});

beforeEach(() => {
  vi.stubGlobal('fetch', () =>
    Promise.resolve(
      new Response(JSON.stringify({ points: [point(400, 50), point(60, 60), point(7, 70)] })),
    ),
  );
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('draws the estimated maximum of the last three months and the best of them', async () => {
  render(<ExerciseGraph id={1} version={0} onOpen={vi.fn()} />);
  expect(await screen.findByRole('img', { name: /Расчётный максимум/ })).toBeTruthy();
  expect(document.querySelectorAll('svg.xg circle')).toHaveLength(2); // the year-old one is out
  expect(screen.getByText('Лучшее за период').nextSibling?.textContent).toBe('91 кг');
});

test('the period widens to all workouts', async () => {
  render(<ExerciseGraph id={1} version={0} onOpen={vi.fn()} />);
  await screen.findByRole('img');
  fireEvent.click(screen.getByRole('button', { name: 'Всё' }));
  expect(document.querySelectorAll('svg.xg circle')).toHaveLength(3);
});

test('draws a line of its own colour for each repetition count and hides one on a tap', async () => {
  render(<ExerciseGraph id={1} version={0} onOpen={vi.fn()} />);
  await screen.findByRole('img');
  fireEvent.click(screen.getByRole('button', { name: 'Вес на повторы' }));
  expect(screen.getByText(/ровно столько повторов/)).toBeTruthy();
  expect(document.querySelectorAll('svg.xg polyline.line')).toHaveLength(2);
  fireEvent.click(screen.getByRole('button', { name: '6 повт.' }));
  expect(document.querySelectorAll('svg.xg polyline.line')).toHaveLength(1);
  expect(screen.getByText('Лучшее за период').nextSibling?.textContent).toBe('70 кг');

  fireEvent.click(screen.getByRole('button', { name: 'Объём' }));
  expect(screen.getByText('Лучшее за период').nextSibling?.textContent).toMatch(/кг$/);
});

test('says what the estimate was made of', async () => {
  render(<ExerciseGraph id={1} version={0} onOpen={vi.fn()} />);
  await screen.findByRole('img');
  expect(screen.getByText(/Из подхода 75×6: 75 × \(1 \+ 6 \/ 30\)/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Макс. вес' }));
  expect(screen.getByText('Подходы: 70×8, 75×6')).toBeTruthy();
});

test('a swipe along the chart moves the chosen workout', async () => {
  render(<ExerciseGraph id={1} version={0} onOpen={vi.fn()} />);
  const chart = await screen.findByRole('img');
  chart.getBoundingClientRect = () => ({ left: 0, width: 340 }) as DOMRect;
  fireEvent.pointerDown(chart, { clientX: 330, buttons: 1 });
  fireEvent.pointerMove(chart, { clientX: 40, buttons: 1 });
  expect(screen.getByText('Из подхода 65×6: 65 × (1 + 6 / 30)')).toBeTruthy();
});

test('a tap on the chart picks a workout that can be opened', async () => {
  const onOpen = vi.fn();
  render(<ExerciseGraph id={1} version={0} onOpen={onOpen} />);
  await screen.findByRole('img');
  fireEvent.click(screen.getByRole('button', { name: 'Открыть тренировку' }));
  expect(onOpen).toHaveBeenCalledWith(8); // the latest workout is chosen at first
});

test('says so when there is nothing to draw', async () => {
  vi.stubGlobal('fetch', () => Promise.resolve(new Response(JSON.stringify({ points: [] }))));
  render(<ExerciseGraph id={1} version={0} onOpen={vi.fn()} />);
  expect(await screen.findByText(/график появится после первых подходов/)).toBeTruthy();
});

test('reads the value of a metric from a point', () => {
  const p = point(1, 60);
  expect(valueOf(p, 'weight', 8)).toBe(60);
  expect(valueOf(p, 'byReps', 8)).toBe(60);
  expect(valueOf(p, 'byReps', 12)).toBeNull();
});

test('steps are round', () => {
  expect(niceStep(40)).toBe(10);
  expect(niceStep(9)).toBe(5);
  expect(niceStep(2000)).toBe(500);
});
