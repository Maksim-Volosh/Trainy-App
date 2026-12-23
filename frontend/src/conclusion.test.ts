import { expect, test } from 'vitest';

import type { Suggestion } from './api/client';
import { ru } from './i18n/ru';
import { conclusion } from './screens/conclusion';
import { reasonText } from './screens/SuggestionBlock';

type Reason = Suggestion['reasons'][number];

// The compiler asks for every code here; the test asks for its text.
const CODES: Record<Reason['code'], true> = {
  first_time: true,
  first_time_light: true,
  probe_up: true,
  probe_found: true,
  top_reached: true,
  add_reps: true,
  proven: true,
  secure_first: true,
  sets_short: true,
  all_done: true,
  limit_reached: true,
  too_easy: true,
  bold_by_answer: true,
  far_above: true,
  other_range: true,
  missed_once: true,
  missed_twice: true,
  missed_far: true,
  missed_growing: true,
  new_weight_again: true,
  new_weight_back: true,
  rotation_hold: true,
  long_gap_hold: true,
  long_gap_ease: true,
  break_hold: true,
  break_reduce: true,
  break_reduce_personal: true,
  returning: true,
  short_sick: true,
  short_injury: true,
  injury_warning: true,
  too_heavy: true,
  offer_more: true,
  goal_kept: true,
  more_reps: true,
  off_range: true,
  took_weight: true,
  pain_hold: true,
  readiness_hold: true,
  at_floor: true,
  no_help: true,
  new_weight_ok: true,
  rest_more: true,
  enough_for_today: true,
  easy_later: true,
  ahead: true,
  above_ceiling: true,
  light_week: true,
  keep_reserve: true,
};

const reason = (code: Reason['code'], weight: number, params: Reason['params'] = {}): Reason => ({
  rule: 'break',
  code,
  weight,
  params,
});

const suggestion = (
  weight: number,
  reasons: Reason[],
  more: Partial<Suggestion> = {},
): Suggestion => ({
  weight,
  previous_weight: weight,
  next_weight: null,
  reps_low: 8,
  reps_high: 12,
  sets: 3,
  scheme: 'straight',
  lead_ins: [],
  reasons,
  flags: [],
  options: [],
  targets: null,
  main: reasons.at(-1)!.code,
  would_be: null,
  limit: null,
  ...more,
});

test('has a text for every code', () => {
  for (const code of Object.keys(CODES)) expect(ru).toHaveProperty([`coach.${code}`]);
});

const off = reason('off_range', 120, { heavy: '140', reps: '3', usual: '120' });
const reduced = { days: '47', percent: '10', before: '90', n: '3' };

test.each([
  [
    'add repetitions',
    suggestion(60, [reason('add_reps', 60, { top: '12' })]),
    'Вес тот же. Добираем до 12 повторений во всех подходах, потом прибавим.',
  ],
  [
    'a weight reached after a failure with a heavier one',
    suggestion(115, [reason('add_reps', 115, { top: '12', done: '8', after: '120' })]),
    'Берём 115 кг: на нём ты дошёл до 8 повторов после отказа на 120 кг. Если пойдёт тяжело, снизим. Добираем до 12 повторений во всех подходах, потом прибавим.',
  ],
  [
    'a big step',
    suggestion(20, [reason('more_reps', 20, { top: '15', step: '2.5', percent: '12' })]),
    'Следующий вес сразу на 12 % тяжелее (2,5 кг). Сначала доберём до 15 повторений. Если есть шаг меньше, поменяй его в настройках упражнения.',
  ],
  [
    'a lighter start with the way back',
    suggestion(80, [reason('break_reduce', 80, reduced)], { would_be: 90 }),
    'Мышцы отдыхали 47 дней, поэтому начинаем легче: 80 кг. Если пойдёт хорошо, через 3 тренировки вернёмся к 90 кг. Без этого было бы 90 кг.',
  ],
  [
    'a lighter start after sets that all reached the top',
    suggestion(
      57.5,
      [
        reason('top_reached', 57.5, { top: '12', step: '2.5' }),
        reason('break_reduce', 57.5, { days: '30', before: '60', n: '1' }),
      ],
      { would_be: 62.5 },
    ),
    'До перерыва все подходы доходили до 12, и я бы прибавил, было бы 62,5 кг. Но так как мышцы отдыхали 30 дней, начинаем легче: 57,5 кг. Если пойдёт хорошо, через 1 тренировку вернёмся к 60 кг.',
  ],
  [
    'a lighter start with nothing to come back to',
    suggestion(80, [reason('break_reduce', 80, { days: '47', percent: '10' })]),
    'Мышцы отдыхали 47 дней, поэтому начинаем легче: 80 кг.',
  ],
  [
    'the way back',
    suggestion(85, [reason('returning', 85, { before: '90', step: '5' })]),
    'Возвращаемся к 90 кг. Все подходы получились, прибавляем 5 кг.',
  ],
  [
    'the limit',
    suggestion(60, [reason('limit_reached', 60)], { would_be: 62.5 }),
    'Всё сделано, но каждый подход был на пределе. Один раз закрепим этот вес, потом прибавим. Без этого было бы 62,5 кг.',
  ],
  [
    'pain, with no heavier weight',
    suggestion(80, [reason('pain_hold', 80)], { would_be: 85 }),
    'Здесь было неприятно, поэтому вес не прибавляем. Не терпи боль.',
  ],
  [
    'the main code before a warning',
    suggestion(50, [reason('short_injury', 50, { days: '3' }), reason('injury_warning', 50)], {
      main: 'short_injury',
      flags: ['injury'],
      would_be: 52.5,
    }),
    'После травмы лучше не спешить: сегодня без прибавки.',
  ],
  [
    'a far heavier set left out',
    suggestion(120, [off]),
    'В прошлый раз твой рабочий вес был 120 кг, возьмём его за основу: 140\u00a0кг\u00a0×\u00a03 пока тяжеловато.',
  ],
  [
    'a far heavier set after a rest',
    suggestion(115, [off, reason('break_reduce', 115, { days: '25', percent: '4' })], {
      flags: ['after_break'],
    }),
    'В прошлый раз твой рабочий вес был 120 кг, возьмём его за основу: 140\u00a0кг\u00a0×\u00a03 пока тяжеловато. Но мышцы отдыхали 25 дней, поэтому начнём легче: 115 кг.',
  ],
])('says one conclusion: %s', (_, given, expected) => {
  expect(conclusion(given)).toBe(expected);
});

test('names the usual weight in the short line and what became of it', () => {
  const left = reason('off_range', 0, { heavy: '140', reps: '3', usual: '120' });
  const short = (weight: number) => reasonText(left, suggestion(weight, [left]));

  expect(short(120)).toBe('Берём за основу 120 кг.');
  expect(short(115)).toBe('Берём за основу 120 кг, после отдыха чуть легче.');
  expect(short(125)).toBe('Берём за основу 120 кг и прибавляем.');
});
