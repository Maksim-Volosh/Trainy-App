// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { MuscleBars } from './screens/MuscleBars';

beforeEach(() => {
  vi.stubGlobal('fetch', () => Promise.resolve(new Response('{"goal": "muscle"}')));
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const marks = () =>
  [...document.querySelectorAll<HTMLElement>('.bar i')].map((mark) => mark.dataset.sets);

const muscle = { muscle: 'chest' as const, sets: 6, planned: null, sources: [] };

test('shows the corridor of weekly sets without an own goal', () => {
  render(<MuscleBars muscles={[{ ...muscle, target: null }]} />);
  expect(marks()).toEqual(['4', '10', '20']);

  fireEvent.click(screen.getByRole('heading').querySelector('button')!);
  expect(screen.getByText(/Это ориентир, не норма/)).toBeTruthy();
});

test('an own goal replaces the corridor', () => {
  render(<MuscleBars muscles={[{ ...muscle, target: 12 }]} />);
  expect(marks()).toEqual(['12']);
});
