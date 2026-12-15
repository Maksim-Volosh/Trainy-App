// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { ImproveProgram } from './screens/ImproveProgram';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function server(body: unknown) {
  vi.stubGlobal('fetch', (url: string) => {
    const answer = url.includes('coach-settings')
      ? { accents: [] }
      : url.includes('improvement')
        ? { gaps: [], days: [], budget_minutes: null }
        : body;
    return Promise.resolve(new Response(JSON.stringify(answer)));
  });
}

const base = { muscles: [], days: [], budget_minutes: 60 };

test('says what is missing, then what is little, with the numbers of the engine', async () => {
  server({
    ...base,
    verdict: 'needs_work',
    findings: [
      { kind: 'low', muscle: 'chest', value: 3.5, norm: 6, day: null, lacking: null },
      { kind: 'missing', muscle: 'abs', value: null, norm: 6, day: null, lacking: null },
    ],
  });
  render(<ImproveProgram id={1} version={0} onPick={vi.fn()} onCreated={vi.fn()} />);
  expect(await screen.findByText('Пока есть пробелы')).toBeTruthy();
  const cards = screen.getAllByRole('listitem').map((li) => li.textContent);
  expect(cards[0]).toContain('Пресс: пока нет');
  expect(cards[1]).toContain('3,5 подх. в неделю, лучше от 6');
});

test('a program without findings is told to be fine', async () => {
  server({ ...base, verdict: 'good', findings: [] });
  render(<ImproveProgram id={1} version={0} onPick={vi.fn()} onCreated={vi.fn()} />);
  expect(await screen.findByText('Программа в порядке')).toBeTruthy();
  expect(screen.getByText('Замечаний нет.')).toBeTruthy();
});

test('the lesser side of push and pull is named', async () => {
  server({
    ...base,
    verdict: 'can_improve',
    findings: [{ kind: 'push_pull', muscle: null, value: 4, norm: 10, day: null, lacking: 'pull' }],
  });
  render(<ImproveProgram id={1} version={0} onPick={vi.fn()} onCreated={vi.fn()} />);
  expect(await screen.findByText('Тяги меньше, чем жимов')).toBeTruthy();
});

test('at most two groups can be picked as a priority', async () => {
  server({ ...base, verdict: 'good', findings: [] });
  render(<ImproveProgram id={1} version={0} onPick={vi.fn()} onCreated={vi.fn()} />);
  fireEvent.click(await screen.findByRole('button', { name: 'Грудь' }));
  fireEvent.click(screen.getByRole('button', { name: 'Плечи' }));
  expect((screen.getByRole('button', { name: 'Ноги' }) as HTMLButtonElement).disabled).toBe(true);
  expect(screen.getByText(/Выбрано две группы/)).toBeTruthy();
});
