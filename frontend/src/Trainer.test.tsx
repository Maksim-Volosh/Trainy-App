// @vitest-environment jsdom
import { act, cleanup, render } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { TrainerReply } from './screens/Trainer';

beforeEach(() => {
  vi.useFakeTimers();
  vi.stubGlobal('matchMedia', () => ({ matches: false }));
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

test('the reply is typed out letter by letter and ends as plain text', () => {
  const { container } = render(<TrainerReply>Привет, тренер</TrainerReply>);
  expect(container.querySelector('.untyped')?.textContent).toBe('Привет, тренер');

  act(() => void vi.advanceTimersByTime(800));
  for (let letter = 0; letter < 6; letter += 1) act(() => void vi.advanceTimersByTime(20));
  expect(container.querySelector('.untyped')?.textContent).toBe(' тренер');

  for (let letter = 0; letter < 20; letter += 1) act(() => void vi.advanceTimersByTime(20));
  expect(container.querySelector('.untyped')).toBeNull();
  expect(container.querySelector('.bubble')?.textContent).toBe('Привет, тренер');
});
