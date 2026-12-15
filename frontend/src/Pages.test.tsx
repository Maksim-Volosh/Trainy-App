// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { Consent } from './screens/Consent';
import { DeleteData } from './screens/DeleteData';
import { Feedback } from './screens/Feedback';
import { Welcome } from './screens/Prologue';

const requests: { method: string; url: string; body: unknown }[] = [];
let status = 204;

beforeEach(() => {
  requests.length = 0;
  status = 204;
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    requests.push({
      method: init.method ?? 'GET',
      url,
      body: init.body && JSON.parse(init.body as string),
    });
    return Promise.resolve(new Response(null, { status }));
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test('feedback is sent with its kind and the version, then thanked', async () => {
  render(<Feedback onDone={vi.fn()} />);
  const send = screen.getByRole('button', { name: 'Отправить' });
  expect((send as HTMLButtonElement).disabled).toBe(true);

  fireEvent.click(screen.getByRole('button', { name: 'Идея' }));
  fireEvent.change(screen.getByLabelText(/Что случилось/), { target: { value: 'Тёмная тема' } });
  fireEvent.click(send);

  expect(await screen.findByText('Спасибо, отправлено')).toBeTruthy();
  expect(requests).toEqual([
    {
      method: 'POST',
      url: '/api/me/feedback',
      body: { kind: 'idea', text: 'Тёмная тема', app_version: '1.0' },
    },
  ]);
});

test('a failed feedback keeps the text and says so', async () => {
  status = 500;
  render(<Feedback onDone={vi.fn()} />);
  fireEvent.change(screen.getByLabelText(/Что случилось/), { target: { value: 'Не работает' } });
  fireEvent.click(screen.getByRole('button', { name: 'Отправить' }));

  expect(await screen.findByText(/Не отправилось/)).toBeTruthy();
  expect((screen.getByLabelText(/Что случилось/) as HTMLTextAreaElement).value).toBe('Не работает');
});

test('the data goes only after the word is written', async () => {
  render(<DeleteData />);
  const remove = screen.getByRole('button', { name: 'Удалить всё навсегда' });
  expect((remove as HTMLButtonElement).disabled).toBe(true);

  fireEvent.change(screen.getByLabelText(/напиши слово/), { target: { value: 'удалить' } });
  expect((remove as HTMLButtonElement).disabled).toBe(false);
  fireEvent.click(remove);

  expect(await screen.findByText('Данные удалены')).toBeTruthy();
  expect(requests).toEqual([{ method: 'DELETE', url: '/api/me', body: undefined }]);
});

test('the welcome screen opens the terms and the policy', () => {
  const onLegal = vi.fn();
  render(<Welcome onStart={vi.fn()} onLegal={onLegal} />);

  fireEvent.click(screen.getByRole('button', { name: 'Условия использования' }));
  fireEvent.click(screen.getByRole('button', { name: 'Политика конфиденциальности' }));
  expect(onLegal.mock.calls).toEqual([['terms'], ['privacy']]);
});

test('the consent screen opens only after every item is ticked, then sends them with the version', async () => {
  const onDone = vi.fn();
  render(<Consent version="2026-12-17" onDone={onDone} />);
  const go = screen.getByRole('button', { name: 'Продолжить' }) as HTMLButtonElement;
  const boxes = screen.getAllByRole('checkbox') as HTMLInputElement[];

  expect(boxes).toHaveLength(4);
  expect(boxes.every((box) => !box.checked)).toBe(true);
  for (const box of boxes.slice(0, 3)) {
    fireEvent.click(box);
    expect(go.disabled).toBe(true);
  }
  fireEvent.click(boxes[3]);
  expect(go.disabled).toBe(false);
  fireEvent.click(go);

  await vi.waitFor(() => expect(onDone).toHaveBeenCalled());
  expect(requests).toEqual([
    {
      method: 'POST',
      url: '/api/me/consent',
      body: { version: '2026-12-17', terms: true, privacy: true, health: true, age: true },
    },
  ]);
});

test('a failed consent says so and stays on the screen', async () => {
  status = 500;
  const onDone = vi.fn();
  render(<Consent version="2026-12-17" onDone={onDone} />);
  for (const box of screen.getAllByRole('checkbox')) fireEvent.click(box);
  fireEvent.click(screen.getByRole('button', { name: 'Продолжить' }));

  expect(await screen.findByRole('alert')).toBeTruthy();
  expect(onDone).not.toHaveBeenCalled();
});

test('the documents can be read from the consent screen and the ticks stay', () => {
  render(<Consent version="2026-12-17" onDone={vi.fn()} />);
  fireEvent.click(screen.getAllByRole('checkbox')[0]);
  fireEvent.click(screen.getAllByRole('button', { name: 'Политика конфиденциальности' })[0]);
  expect(screen.getByRole('heading', { name: 'Политика конфиденциальности' })).toBeTruthy();

  fireEvent.click(screen.getByRole('button', { name: 'Назад' }));
  expect((screen.getAllByRole('checkbox')[0] as HTMLInputElement).checked).toBe(true);
});
