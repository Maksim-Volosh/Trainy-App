// @vitest-environment jsdom
import { render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import { cleanup } from '@testing-library/react';

import { RecordCelebration } from './RecordCelebration';

const gold = {
  color: 'gold' as const,
  kinds: ['weight' as const],
  form_returned: false,
  before_weight: 77.5,
};

afterEach(cleanup);

test('stays quiet for sets that were already there and speaks for a new record', () => {
  const old = { id: 1, weight: 80, reps: 8, record: gold };
  const view = render(<RecordCelebration sets={[old]} name="Жим" />);
  expect(screen.queryByRole('status')).toBeNull();
  view.rerender(
    <RecordCelebration sets={[old, { id: 2, weight: 82.5, reps: 8, record: gold }]} name="Жим" />,
  );
  expect(screen.getByRole('status').textContent).toContain('Новый рекорд');
  expect(screen.getByRole('status').textContent).toContain('82,5');
});

test('does not celebrate the check mark of a returned form', () => {
  const view = render(<RecordCelebration sets={[]} name="Жим" />);
  const form = { color: 'form' as const, kinds: [], form_returned: true };
  view.rerender(
    <RecordCelebration sets={[{ id: 3, weight: 80, reps: 8, record: form }]} name="Жим" />,
  );
  expect(screen.queryByRole('status')).toBeNull();
});
