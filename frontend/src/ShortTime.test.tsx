// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { type TodayDay } from './api/client';
import { ShortTimeSheet, usualBudget } from './screens/ShortTime';

afterEach(cleanup);

const DAY: TodayDay = {
  id: 1,
  name: 'Грудь',
  number: 1,
  total: 1,
  minutes: 54,
  usual_minutes: 45,
  plan: {
    budget: 30,
    minutes_estimate: 29,
    fits: true,
    changes: [
      { kind: 'warmup', exercise_id: null, name: null, before: 2, after: 1 },
      { kind: 'rest', exercise_id: 1, name: 'Жим', before: 150, after: 120 },
      { kind: 'rest', exercise_id: 2, name: 'Махи', before: 90, after: 75 },
      { kind: 'sets', exercise_id: 2, name: 'Махи', before: 3, after: 2 },
      { kind: 'removed', exercise_id: 3, name: 'Разгибание ног', before: null, after: null },
    ],
  },
  exercises: [],
  ask_break_reason: false,
  can_report: false,
};

test('the sheet shows what would be cut and starts with that', () => {
  const onStart = vi.fn();
  const onBudget = vi.fn();
  render(
    <ShortTimeSheet
      day={DAY}
      budget={30}
      busy={false}
      onBudget={onBudget}
      onStart={onStart}
      onClose={() => {}}
    />,
  );
  screen.getByText('Разминка: 1 подход вместо 2');
  screen.getByText('Отдых короче: 2:00 и 1:15');
  screen.getByText('Махи: 2 подхода вместо 3');
  screen.getByText('Убрано на сегодня: Разгибание ног');
  screen.getByText('Выйдет около 29 мин');
  fireEvent.click(screen.getByRole('button', { name: 'Начать за 29 мин' }));
  expect(onStart).toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: 'Отмена' }));
  expect(onBudget).toHaveBeenCalledWith(null);
});

test('only a time among the chips is chosen in advance', () => {
  expect(usualBudget(DAY)).toBe(45);
  expect(usualBudget({ ...DAY, usual_minutes: 75 })).toBeNull();
});
