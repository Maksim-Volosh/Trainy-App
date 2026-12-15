// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { ImproveGaps } from './screens/ImproveGaps';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const option = (id: number, name: string) => ({
  exercise_id: id,
  name,
  slug: null,
  equipment: 'cable',
  is_compound: false,
});
const improvement = {
  gaps: [
    {
      muscle: 'abs',
      kind: 'missing',
      sets: 0,
      target: 6,
      day_id: 7,
      sets_per_visit: 3,
      options: [option(1, 'Скручивания в блоке'), option(2, 'Планка')],
    },
  ],
  days: [
    { id: 7, name: 'День А', minutes: 50 },
    { id: 8, name: 'День Б', minutes: 40 },
  ],
  budget_minutes: 60,
};

function server(over: boolean) {
  const calls: { url: string; body: unknown }[] = [];
  vi.stubGlobal('fetch', (url: string, init?: RequestInit) => {
    if (init?.method === 'POST') {
      calls.push({ url, body: JSON.parse(init.body as string) });
      if (url.endsWith('/preview')) {
        const trim = (JSON.parse(init.body as string) as { time?: string }).time === 'trim';
        return Promise.resolve(
          new Response(
            JSON.stringify({
              days: [
                {
                  name: 'День А',
                  before: 50,
                  after: over && !trim ? 70 : 55,
                  over: over && !trim,
                  removed: trim ? ['Сгибания рук'] : [],
                },
              ],
            }),
          ),
        );
      }
      return Promise.resolve(new Response(JSON.stringify({ id: 99 })));
    }
    return Promise.resolve(new Response(JSON.stringify(improvement)));
  });
  return calls;
}

const render_ = (onCreated = vi.fn()) =>
  render(<ImproveGaps id={3} version={0} onPick={vi.fn()} onCreated={onCreated} />);

test('the advised exercise is chosen to begin with and goes into the copy', async () => {
  const calls = server(false);
  const onCreated = vi.fn();
  render_(onCreated);
  expect(await screen.findByText('Пресс: сейчас 0 из 6 подх. в неделю')).toBeTruthy();
  expect(screen.getByText('Рекомендую')).toBeTruthy();
  fireEvent.click(screen.getByText('Создать копию с изменениями'));
  await waitFor(() => expect(onCreated).toHaveBeenCalledWith({ id: 99 }));
  expect(calls.at(-1)?.body).toMatchObject({
    choices: [{ muscle: 'abs', exercise_id: 1, day_id: 7, sets: 3 }],
  });
});

test('another exercise can be picked, or the gap left as it is', async () => {
  const calls = server(false);
  render_();
  fireEvent.click(await screen.findByText('Планка'));
  fireEvent.click(screen.getByText('Создать копию с изменениями'));
  await waitFor(() => expect(calls.length).toBeGreaterThan(1));
  expect(calls.at(-1)?.body).toMatchObject({ choices: [{ exercise_id: 2 }] });

  fireEvent.click(screen.getByText('Не добавлять'));
  expect((screen.getByText('Создать копию с изменениями') as HTMLButtonElement).disabled).toBe(
    true,
  );
});

test('a day that grows too long gets two ways out', async () => {
  const calls = server(true);
  const onCreated = vi.fn();
  render_(onCreated);
  fireEvent.click(await screen.findByText('Создать копию с изменениями'));
  expect(await screen.findByText('День станет дольше, чем время из анкеты')).toBeTruthy();
  expect(screen.getByText('Уйдёт: Сгибания рук.')).toBeTruthy();
  expect(screen.getByText('Время тренировки в профиле станет 70 мин.')).toBeTruthy();
  expect(onCreated).not.toHaveBeenCalled();

  fireEvent.click(screen.getByText('Оставить дольше и поменять время'));
  await waitFor(() => expect(onCreated).toHaveBeenCalled());
  expect(calls.at(-1)?.body).toMatchObject({ time: 'extend' });
});
