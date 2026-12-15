// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { Catalog } from './screens/Catalog';

const day = (name: string) => ({
  name,
  minutes: 55,
  exercises: [{ exercise_id: 1, name: 'Присед', sets: 3, reps_low: 8, reps_high: 12 }],
});
const program = (id: string, name: string, reasons: string[]) => ({
  id,
  name,
  tagline: `Коротко о ${name}`,
  why: `Почему ${name}`,
  days_per_week: 3,
  level_from: 0,
  sets: 3,
  reps_low: 8,
  reps_high: 12,
  fit: 90,
  reasons,
  days: [day('День А')],
  adjustments: [],
});

const requests: string[] = [];

beforeEach(() => {
  requests.length = 0;
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    requests.push(`${init.method} ${url}`);
    const body = url.startsWith('/api/templates/catalog')
      ? [
          program('full3', 'Всё тело, 3 дня', ['days', 'level']),
          program('ppl', 'Жим, тяга, ноги', []),
        ]
      : { id: 5 };
    return Promise.resolve(new Response(JSON.stringify(body)));
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('shows the programs in the order of the server and marks the first as the best', async () => {
  render(<Catalog onTaken={vi.fn()} />);
  expect(await screen.findByText('Всё тело, 3 дня')).toBeTruthy();
  expect(screen.getByText('Лучший выбор')).toBeTruthy();
  const names = screen.getAllByRole('button').map((b) => b.textContent ?? '');
  expect(names.findIndex((n) => n.includes('Всё тело'))).toBeLessThan(
    names.findIndex((n) => n.includes('Жим, тяга')),
  );
});

test('asks for the catalogue with the days of the history', async () => {
  render(<Catalog days={4} onTaken={vi.fn()} />);
  await screen.findByText('Всё тело, 3 дня');
  expect(requests[0]).toBe('GET /api/templates/catalog?days_per_week=4');
});

test('opens a program with the reasons and takes it', async () => {
  const onTaken = vi.fn();
  render(<Catalog onTaken={onTaken} />);
  fireEvent.click(await screen.findByText('Всё тело, 3 дня'));
  expect(screen.getByText('Почему Всё тело, 3 дня')).toBeTruthy();
  expect(screen.getByText('по числу дней')).toBeTruthy();
  expect(screen.getByText('Присед')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Взять эту программу' }));
  await vi.waitFor(() => expect(onTaken).toHaveBeenCalledWith({ id: 5 }));
  expect(requests).toContain('POST /api/programs/from-catalog/full3');
});

test('the program the user has now is marked as current instead of the best fit', async () => {
  vi.stubGlobal('fetch', () =>
    Promise.resolve(
      new Response(
        JSON.stringify([
          { ...program('full3', 'Full Body, 3 дня', ['days']), is_current: true },
          { ...program('ppl', 'PPL, 6 дней', []), is_current: false },
        ]),
      ),
    ),
  );
  render(<Catalog onTaken={vi.fn()} />);
  expect(await screen.findByText('Текущая')).toBeTruthy();
  expect(screen.queryByText('Лучший выбор')).toBeNull();
});
