// @vitest-environment jsdom
import { act, cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { notify } from './notify';
import { Toasts } from './screens/Toasts';

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

test('says what was done, then fades out by itself', () => {
  vi.useFakeTimers();
  render(<Toasts />);
  expect(screen.queryByRole('status')).toBeNull();

  act(() => notify('deleted'));
  expect(screen.getByRole('status').textContent).toContain('Удалено');

  act(() => vi.advanceTimersByTime(2300));
  expect(screen.getByRole('status').className).toContain('leaving');

  act(() => vi.advanceTimersByTime(300));
  expect(screen.queryByRole('status')).toBeNull();
});

test('a newer notice replaces the one on the screen and restarts the time', () => {
  vi.useFakeTimers();
  render(<Toasts />);
  act(() => notify('saved'));
  act(() => vi.advanceTimersByTime(2000));
  act(() => notify('setDeleted'));

  expect(screen.getByRole('status').textContent).toContain('Подход удалён');
  act(() => vi.advanceTimersByTime(1000));
  expect(screen.getByRole('status').className).not.toContain('leaving');
});
