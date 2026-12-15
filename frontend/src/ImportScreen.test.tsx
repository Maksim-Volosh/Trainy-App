// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { ImportScreen } from './screens/ImportScreen';

const exercise = (id: number, name: string) => ({
  id,
  name,
  primary_muscles: ['chest'],
  equipment: 'barbell',
  is_custom: false,
  is_done: false,
  is_compound: true,
  image: null,
  slug: null,
});
const PREVIEW = {
  id: 7,
  filename: 'lifta.csv',
  workouts: 8,
  sets: 177,
  skipped_lines: 0,
  first_day: '2026-10-07',
  last_day: '2026-12-08',
  matches: [
    { name: 'Bench Press', sets: 40, exercise_id: 1, confidence: 'exact' },
    { name: 'Lever Seated Fly', sets: 10, exercise_id: 2, confidence: 'guess' },
    { name: 'Behind Back Finger Curl', sets: 9, exercise_id: null, confidence: 'none' },
  ],
};
const requests: { method: string; url: string; body?: unknown }[] = [];

beforeEach(() => {
  requests.length = 0;
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    const method = init.method ?? 'GET';
    requests.push({ method, url, body: init.body && JSON.parse(init.body as string) });
    const respond = (data: unknown) => Promise.resolve(new Response(JSON.stringify(data)));
    if (url === '/api/imports/pending') return respond(PREVIEW);
    if (url.startsWith('/api/exercises?q=')) {
      return respond([exercise(3, 'Сгибание пальцев за спиной'), exercise(2, 'Бабочка')]);
    }
    if (url.startsWith('/api/exercises')) {
      return respond([exercise(1, 'Жим лёжа'), exercise(2, 'Бабочка')]);
    }
    return respond({ added_workouts: 8, added_sets: 177, duplicate_sets: 0, created_exercises: 1 });
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('the doubtful exercises come first and the sure ones are folded away', async () => {
  render(<ImportScreen onImported={vi.fn()} />);
  expect(await screen.findByText('Проверь упражнения: 2')).toBeTruthy();
  expect(screen.getByText(/Behind Back Finger Curl/)).toBeTruthy();
  expect(screen.getByText('Узнал точно: 1 из 3')).toBeTruthy();
  expect(screen.queryByRole('combobox')).toBeNull();
});

test('an exercise is chosen from the closest ones and sent with the file', async () => {
  const done = vi.fn();
  render(<ImportScreen onImported={done} />);
  fireEvent.click((await screen.findByText(/Behind Back Finger Curl/)).closest('button')!);
  fireEvent.click(await screen.findByRole('button', { name: /Сгибание пальцев за спиной/ }));
  fireEvent.click(screen.getByRole('button', { name: 'Загрузить' }));

  await vi.waitFor(() => expect(done).toHaveBeenCalled());
  const applied = requests.find((r) => r.url.endsWith('/apply'))?.body as {
    choices: { name: string; exercise_id: number | null }[];
  };
  expect(applied.choices).toContainEqual({ name: 'Behind Back Finger Curl', exercise_id: 3 });
  expect(applied.choices).toContainEqual({ name: 'Bench Press', exercise_id: 1 });
});

test('an own exercise can be made instead', async () => {
  const done = vi.fn();
  render(<ImportScreen onImported={done} />);
  fireEvent.click((await screen.findByText(/Lever Seated Fly/)).closest('button')!);
  fireEvent.click(await screen.findByRole('button', { name: 'Создать своё' }));
  fireEvent.click(screen.getByRole('button', { name: 'Загрузить' }));
  await vi.waitFor(() => expect(done).toHaveBeenCalled());
  const applied = requests.find((r) => r.url.endsWith('/apply'))?.body as {
    choices: { name: string; exercise_id: number | null }[];
  };
  expect(applied.choices).toContainEqual({ name: 'Lever Seated Fly', exercise_id: null });
});
