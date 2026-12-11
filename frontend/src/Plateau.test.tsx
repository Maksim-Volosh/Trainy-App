// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { PlateauOptions } from './screens/Plateau';
import { TrendChart } from './screens/Trend';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const exercise = {
  id: 3,
  name: 'Жим штанги лёжа',
  is_compound: true,
  movement_type: 'push',
  primary_muscles: ['chest'],
};
const planned = {
  exercise_id: 3,
  name: 'Жим штанги лёжа',
  scheme: 'straight',
  sets: 3,
  reps_low: 8,
  reps_high: 12,
  progression: 'reps',
  rest_seconds: null,
  custom: false,
  priority: null,
  superset_group: null,
};
const program = {
  id: 1,
  name: 'Верх и низ',
  schedule: 'sequence',
  is_active: true,
  defaults: { scheme: 'straight', sets: 3, reps_low: 8, reps_high: 12, progression: 'reps' },
  days: [{ id: 2, name: 'Верх', weekdays: [], exercises: [planned] }],
};

function server() {
  const saved = vi.fn();
  vi.stubGlobal('fetch', (url: string, init?: RequestInit) => {
    if (init?.method === 'PUT') saved(JSON.parse(init.body as string));
    const body = url.includes('/programs/')
      ? program
      : url.endsWith('/programs')
        ? [{ id: 1, name: program.name, is_active: true, days: 1 }]
        : exercise;
    return Promise.resolve(new Response(JSON.stringify(body)));
  });
  vi.stubGlobal('confirm', () => true);
  return saved;
}

test('one more set', async () => {
  const saved = server();
  render(<PlateauOptions exerciseId={3} onClose={vi.fn()} change="add_set" />);

  fireEvent.click(await screen.findByText('Добавить подход: 3 → 4'));
  await waitFor(() => expect(saved).toHaveBeenCalled());
  expect(saved.mock.calls[0][0].days[0].exercises[0]).toMatchObject({ sets: 4, custom: true });
});

test('the trend names the point and says when the rise only brings the level back', () => {
  const points = [100, 100, 90, 100].map((e1rm, i) => ({
    date: `2020-11-0${i + 1}`,
    e1rm,
    weight: 80,
    reps: 8,
    set_date: `2020-11-0${i + 1}`,
  }));
  render(<TrendChart trend={{ points, change_percent: 0, since: '2020-11-01' }} />);
  expect(screen.getByText(/4 ноября 2020: уровень 100 кг/)).toBeTruthy();
  expect(screen.getByText(/возврат после спада/)).toBeTruthy();
});
