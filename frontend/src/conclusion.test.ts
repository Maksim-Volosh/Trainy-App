import { expect, test } from 'vitest';

import type { Suggestion } from './api/client';
import { conclusion } from './screens/conclusion';
import { reasonText } from './screens/SuggestionBlock';

type Reason = Suggestion['reasons'][number];

const reason = (code: Reason['code'], weight: number, params: Reason['params'] = {}): Reason => ({
  rule: 'break',
  code,
  weight,
  params,
});

const suggestion = (weight: number, previous: number, ...reasons: Reason[]): Suggestion => ({
  weight,
  previous_weight: previous,
  reps_low: 8,
  reps_high: 12,
  sets: 3,
  scheme: 'straight',
  lead_ins: [],
  reasons,
  flags: [],
  options: [],
});

test('says in one conclusion why a weight that is due waits after a rest', () => {
  const held = suggestion(
    60,
    60,
    reason('top_reached', 65, { top: '12', step: '5' }),
    reason('break_hold', 60, { days: '13', percent: '0' }),
  );

  expect(conclusion(held)).toBe(
    'В прошлый раз всё получилось, и пора бы прибавить, но мышцы отдыхали 13 дней. ' +
      'Сегодня закрепим 60 кг. Пойдёт хорошо, в следующий раз возьмём 65 кг.',
  );
});

test('speaks only of the lighter start after a long rest', () => {
  const lighter = suggestion(
    70,
    90,
    reason('top_reached', 95, { top: '12', step: '5' }),
    reason('break_reduce', 70, { days: '47', percent: '20' }),
  );

  expect(conclusion(lighter)).toBe(
    'Мышцы отдыхали 47 дней, поэтому начинаем легче: 70 кг вместо 90 кг. ' +
      'За пару тренировок вернём вес.',
  );
});

test('keeps the rest in mind when a far heavier set is left out', () => {
  const off = suggestion(
    115,
    140,
    reason('break_reduce', 115, { days: '16', percent: '5' }),
    reason('off_range', 115, { heavy: '140', reps: '3', usual: '120' }),
  );

  expect(conclusion(off)).toBe(
    'В прошлый раз твой рабочий вес был 120 кг, возьмём его за основу: 140\u00a0кг\u00a0×\u00a03 пока тяжеловато. ' +
      'Но мышцы отдыхали 16 дней, поэтому начнём легче: 115 кг.',
  );
});

test('names the usual weight in the short line and what became of it', () => {
  const off = reason('off_range', 0, { heavy: '140', reps: '3', usual: '120' });
  const short = (weight: number) => reasonText(off, suggestion(weight, 140, off));

  expect(short(120)).toBe('Берём за основу 120 кг.');
  expect(short(115)).toBe('Берём за основу 120 кг, после отдыха чуть легче.');
  expect(short(125)).toBe('Берём за основу 120 кг и прибавляем.');
});
