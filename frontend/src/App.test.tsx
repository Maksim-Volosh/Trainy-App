// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { App } from './App';

function respond(status: number, body: object = {}) {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status }));
  vi.stubGlobal('fetch', fetch);
  return fetch;
}

beforeEach(() => {
  window.scrollTo = vi.fn();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('greets a user from the whitelist', async () => {
  respond(200, { first_name: 'Макс' });
  render(<App />);
  expect(await screen.findByText('Привет, Макс')).toBeTruthy();
});

test('tells a stranger that the app opens soon', async () => {
  respond(403);
  render(<App />);
  expect(await screen.findByText('Trainy скоро откроется')).toBeTruthy();
});

test('asks to open from the bot without valid init data', async () => {
  respond(401);
  render(<App />);
  expect(await screen.findByText('Открой Trainy из бота')).toBeTruthy();
});

test('lets the user retry after a server error', async () => {
  respond(500);
  render(<App />);
  const retry = await screen.findByText('Повторить');
  respond(200, { first_name: 'Макс' });
  fireEvent.click(retry);
  expect(await screen.findByText('Привет, Макс')).toBeTruthy();
});
