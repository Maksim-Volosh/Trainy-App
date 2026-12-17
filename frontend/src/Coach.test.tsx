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
  // jsdom has none; a test may have put its own in.
  Reflect.deleteProperty(document, 'elementFromPoint');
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

test('a hint below the screen waits until the person scrolls to it, and then a moment longer', () => {
  render(
    <>
      <button data-coach="save-program" data-top="9000" />
      <Coach seen={[]} onSeen={vi.fn()} />
    </>,
  );
  look();
  expect(screen.queryByRole('dialog')).toBeNull();

  act(() => document.querySelector('[data-coach]')!.setAttribute('data-top', '300'));
  act(() => vi.advanceTimersByTime(240));
  expect(screen.queryByRole('dialog')).toBeNull();
  look();
  expect(screen.getByRole('dialog')).toBeTruthy();
  expect(window.scrollTo).not.toHaveBeenCalled();
});

test('a target that keeps moving (the page is still being scrolled) gets no hint', () => {
  render(
    <>
      <button data-coach="save-program" data-top="300" />
      <Coach seen={[]} onSeen={vi.fn()} />
    </>,
  );
  const button = document.querySelector('[data-coach]')!;
  for (let top = 300; top > 100; top -= 20) {
    act(() => button.setAttribute('data-top', `${top}`));
    act(() => vi.advanceTimersByTime(200));
  }
  expect(screen.queryByRole('dialog')).toBeNull();
});

test('a target covered by something else (the tab bar) is not outlined', () => {
  const cover = document.createElement('nav');
  document.body.append(cover);
  document.elementFromPoint = vi.fn(() => cover);
  render(
    <>
      <button data-coach="save-program" data-top="700" />
      <Coach seen={[]} onSeen={vi.fn()} />
    </>,
  );
  look();
  expect(screen.queryByRole('dialog')).toBeNull();

  document.elementFromPoint = vi.fn(() => document.querySelector('[data-coach]'));
  act(() => vi.advanceTimersByTime(900));
  expect(screen.getByRole('dialog')).toBeTruthy();
  cover.remove();
});

test('the hint stands where the target is on the screen, the page is not moved', () => {
  render(
    <>
      <button data-coach="save-program" data-top="500" />
      <Coach seen={[]} onSeen={vi.fn()} />
    </>,
  );
  look();
  expect(screen.getByRole('dialog').style.position).toBe('fixed');
  expect(window.scrollTo).not.toHaveBeenCalled();
});

test('the hints go from the top of the screen down, the help last', () => {
  render(
    <>
      <button data-coach="today-help" data-top="10" />
      <button data-coach="start" data-top="600" />
      <button data-coach="today-row" data-top="200" />
      <Coach seen={[]} onSeen={vi.fn()} />
    </>,
  );
  look();
  expect(screen.getByRole('dialog').textContent).toContain('Что делать сегодня');
});
