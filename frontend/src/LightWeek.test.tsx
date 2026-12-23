// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import type { LightWeek } from './api/client';
import { today } from './format';
import { doneText } from './screens/ExerciseBlock';
import { LightWeekOffer, WeekButton, weekEdges } from './screens/LightWeek';
import { lastFull } from './screens/beatLast';
import { WORKOUT } from './testData';

const NORMAL: LightWeek = { on: false, until: null, planned_from: null, offer: false };
let sent: unknown[] = [];
let answer = 204;

beforeEach(() => {
  sent = [];
  answer = 204;
  vi.stubGlobal('fetch', (_: string, init: RequestInit) => {
    sent.push(JSON.parse(init.body as string));
    return Promise.resolve(new Response(answer === 204 ? null : '{}', { status: answer }));
  });
});
afterEach(cleanup);

test('the week ends on its Sunday whichever day it is', () => {
  expect(weekEdges('2026-12-21')).toEqual({ sunday: '2026-12-27', monday: '2026-12-28' });
  expect(weekEdges('2026-12-27')).toEqual({ sunday: '2026-12-27', monday: '2026-12-28' });
});

test('a light week starts today or on Monday', async () => {
  const onChanged = vi.fn();
  render(<WeekButton week={NORMAL} onChanged={onChanged} />);
  fireEvent.click(screen.getByRole('button', { name: 'Обычная неделя' }));
  screen.getByText('С понедельника');
  fireEvent.click(screen.getByText('С сегодня'));
  await vi.waitFor(() => expect(onChanged).toHaveBeenCalled());
  expect(sent).toEqual([{ choice: 'this_week', today: today() }]);
  expect(screen.queryByText('С понедельника')).toBeNull();
});

test('it can be ended early, and a failure is told', async () => {
  answer = 500;
  const onChanged = vi.fn();
  render(<WeekButton week={{ ...NORMAL, on: true }} onChanged={onChanged} />);
  fireEvent.click(screen.getByRole('button', { name: 'Лёгкая неделя' }));
  fireEvent.click(screen.getByText('Закончить'));
  await screen.findByText(/Не сохранено/);
  expect(sent).toEqual([{ choice: 'off', today: today() }]);
  expect(onChanged).not.toHaveBeenCalled();
});

test('the offer is taken from Monday or put off', async () => {
  render(<LightWeekOffer onChanged={() => {}} />);
  fireEvent.click(screen.getByText('Не сейчас'));
  await vi.waitFor(() => expect(sent).toEqual([{ choice: 'later', today: today() }]));
});

test('a light workout is not compared with, and promises no next weight', () => {
  const entry = { workout_id: 1, performed_on: '2026-12-21', sets: [], light_week: true };
  const full = { ...entry, workout_id: 2, light_week: false };
  expect(lastFull([entry, full])).toBe(full);
  expect(doneText(WORKOUT.exercises[0], true, true)).toBe('Все подходы сделаны.');
});
