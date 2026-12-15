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

test('does not run the page to a target that is far away', () => {
  render(
    <>
      <button data-coach="save-program" data-top="9000" />
      <Coach seen={[]} onSeen={vi.fn()} />
    </>,
  );
  look();
  expect(screen.queryByRole('dialog')).toBeNull();
  expect(window.scrollTo).not.toHaveBeenCalled();
});

test('a far hint is waited for in its turn: the later hints do not jump the queue', () => {
  render(
    <>
      <button data-coach="add-exercise" data-top="9000" />
      <button data-coach="save-program" data-top="300" />
      <Coach seen={['program-name', 'add-day']} onSeen={vi.fn()} />
    </>,
  );
  look();
  expect(screen.queryByRole('dialog')).toBeNull();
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

test('the exercise hint comes when its button is on the screen, not when the page ends', () => {
  render(
    <>
      <button data-coach="add-exercise" data-top="500" />
      <button data-coach="add-day" data-top="9000" />
      <Coach seen={['program-name']} onSeen={vi.fn()} />
    </>,
  );
  look();
  expect(screen.getByRole('dialog').textContent).toContain('Упражнения');
});
