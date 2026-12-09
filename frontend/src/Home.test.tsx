// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { Home } from './Home';

const SUMMARY = {
  id: 7,
  name: 'Жим гантелей на наклонной скамье',
  primary_muscles: ['chest'],
  equipment: 'dumbbell',
  is_custom: false,
  image: null,
};
const CARD = {
  ...SUMMARY,
  name_en: 'Incline Dumbbell Press',
  secondary_muscles: [],
  movement_type: 'horizontal_press',
  is_compound: true,
  images: [],
  technique: ['Опускай гантели к верху груди'],
  defaults: { step: 2.5, rest_seconds: 150, weight_type: 'per_dumbbell' },
  settings: { step: null, rest_seconds: null, weight_type: null, note: null },
};

const requests: { method: string; url: string; body: unknown }[] = [];
let createStatus = 201;

beforeEach(() => {
  requests.length = 0;
  createStatus = 201;
  window.scrollTo = vi.fn();
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    const method = init.method ?? 'GET';
    requests.push({ method, url, body: init.body && JSON.parse(init.body as string) });
    if (method === 'PUT') return Promise.resolve(new Response(null, { status: 204 }));
    if (method === 'POST') {
      return Promise.resolve(new Response(JSON.stringify({ id: 7 }), { status: createStatus }));
    }
    const body = url.startsWith('/api/exercises?') ? [SUMMARY] : CARD;
    return Promise.resolve(new Response(JSON.stringify(body)));
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function openList() {
  render(<Home user={{ first_name: 'Макс' }} />);
  fireEvent.click(screen.getByText('Упражнения', { selector: 'button' }));
  return screen.findByText(SUMMARY.name);
}

test('searches the library with the typed text', async () => {
  await openList();
  fireEvent.change(screen.getByLabelText('Поиск'), { target: { value: 'жим' } });
  await vi.waitFor(() => expect(requests.at(-1)?.url).toBe('/api/exercises?q=%D0%B6%D0%B8%D0%BC'));
});

test('opens a card and saves personal settings', async () => {
  fireEvent.click(await openList());
  expect(await screen.findByText('Опускай гантели к верху груди')).toBeTruthy();

  fireEvent.change(screen.getByLabelText('Шаг веса, кг'), { target: { value: '1,25' } });
  fireEvent.click(screen.getByText('Сохранить'));

  expect(await screen.findByText('Сохранено')).toBeTruthy();
  expect(requests.at(-1)).toEqual({
    method: 'PUT',
    url: '/api/exercises/7/settings',
    body: { step: 1.25, rest_seconds: null, weight_type: null, note: null },
  });
});

test('creates an own exercise and explains a duplicate name', async () => {
  await openList();
  fireEvent.click(screen.getByText('Своё упражнение'));

  fireEvent.click(screen.getByText('Сохранить'));
  expect(screen.getByText('Нужны название и хотя бы одна основная мышца.')).toBeTruthy();

  fireEvent.change(screen.getByLabelText('Название'), { target: { value: 'Моя тяга' } });
  fireEvent.click(screen.getAllByText('Широчайшие', { selector: 'button' })[0]);
  createStatus = 409;
  fireEvent.click(screen.getByText('Сохранить'));
  expect(await screen.findByText('Упражнение с таким названием уже есть.')).toBeTruthy();

  createStatus = 201;
  fireEvent.click(screen.getByText('Сохранить'));
  expect(await screen.findByText('Техника')).toBeTruthy();
});
