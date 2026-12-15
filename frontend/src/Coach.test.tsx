// @vitest-environment jsdom
import { act, cleanup, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { Coach } from './Coach';

/** jsdom has no layout: each marked element reports the top given in its `data-top`. */
beforeEach(() => {
  vi.useFakeTimers();
  window.scrollTo = vi.fn();
  Element.prototype.getClientRects = function () {
    return [{}] as unknown as DOMRectList;
  };
  Element.prototype.getBoundingClientRect = function () {
    const top = Number(this.getAttribute('data-top') ?? 0);
    return { top, left: 0, width: 100, height: 40, right: 100, bottom: top + 40 } as DOMRect;
  };
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

const look = () => act(() => vi.advanceTimersByTime(600));

test('shows nothing while a screen is loading, then starts with the first step, not the help', () => {
  const { rerender } = render(
    <>
      <button data-coach="today-help" data-top="10" />
      <div aria-busy="true" />
      <Coach seen={[]} onSeen={vi.fn()} />
    </>,
  );
  look();
  expect(screen.queryByRole('dialog')).toBeNull();

  rerender(
    <>
      <button data-coach="today-help" data-top="10" />
      <button data-coach="start" data-top="300" />
      <Coach seen={[]} onSeen={vi.fn()} />
    </>,
  );
  look();
  expect(screen.getByRole('dialog').textContent).toContain('Начать тренировку');
});

test('a hint far down the page is shown at once, and the page jumps to it without a long scroll', () => {
  Object.defineProperty(document.documentElement, 'scrollHeight', {
    configurable: true,
    value: 20000,
  });
  render(
    <>
      <button data-coach="save-program" data-top="9000" />
      <Coach seen={[]} onSeen={vi.fn()} />
    </>,
  );
  look();
  expect(screen.getByRole('dialog')).toBeTruthy();
  expect(window.scrollTo).toHaveBeenCalledWith(expect.objectContaining({ behavior: 'instant' }));
});

test('a floating button is explained where it stands, without moving the page', () => {
  render(
    <>
      <button data-coach="save-program" data-top="700" style={{ position: 'sticky' }} />
      <Coach seen={[]} onSeen={vi.fn()} />
    </>,
  );
  look();
  expect(screen.getByRole('dialog').style.position).toBe('fixed');
  expect(window.scrollTo).not.toHaveBeenCalled();
});
