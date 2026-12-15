// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { BodyWeightScreen } from './screens/BodyWeight';

const sent: { method: string; url: string; body: unknown }[] = [];
let rows = [
  { id: 1, weighed_on: '2026-12-01', kg: 82 },
  { id: 2, weighed_on: '2026-12-08', kg: 81.2 },
];

beforeEach(() => {
  sent.length = 0;
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    const method = init.method ?? 'GET';
    sent.push({ method, url, body: init.body && JSON.parse(init.body as string) });
    if (method === 'POST') rows = [...rows, { id: 3, weighed_on: '2026-12-15', kg: 80.4 }];
    return Promise.resolve(
      new Response(JSON.stringify(rows), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('shows the last weight, adds a weighing and refuses a nonsense one', async () => {
  render(<BodyWeightScreen />);
  expect((await screen.findAllByText('81,2 кг')).length).toBeGreaterThan(0);
  expect(screen.getByRole('img', { name: /График веса тела/ })).toBeTruthy();

  fireEvent.change(screen.getByLabelText('Вес, кг'), { target: { value: '5' } });
  fireEvent.click(screen.getByRole('button', { name: 'Добавить' }));
  expect(await screen.findByRole('alert')).toBeTruthy();
  expect(sent.filter((r) => r.method === 'POST')).toEqual([]);

  fireEvent.change(screen.getByLabelText('Вес, кг'), { target: { value: '80,4' } });
  fireEvent.click(screen.getByRole('button', { name: 'Добавить' }));
  expect((await screen.findAllByText('80,4 кг')).length).toBeGreaterThan(0);
  const post = sent.find((r) => r.method === 'POST');
  expect(post?.url).toBe('/api/me/weights');
  expect(post?.body).toMatchObject({ kg: 80.4 });
});
