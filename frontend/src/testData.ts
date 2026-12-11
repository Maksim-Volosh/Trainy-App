import type { Today, Workout } from './api/client';

/** An empty home screen: no program, no counter. */
export const TODAY: Today = {
  active: null,
  program_name: null,
  days: [],
  day: null,
  missed: null,
  rest_day: false,
  last_workout: null,
  muscles: null,
  limit_questions: [],
  whats_new: false,
};

export const SETTINGS = {
  vibration: true,
  bot_messages: true,
  rest_compound_seconds: null,
  rest_isolation_seconds: null,
  rest_warmup_seconds: null,
  reserve: true,
  breaks: true,
  adjust: true,
  plateau: true,
  muscle_counter: true,
  muscle_targets: {},
  default_rest_compound: 150,
  default_rest_isolation: 90,
  default_rest_warmup: 60,
};

export const COACH = {
  cautions: [],
  reserve_mode: 'auto',
  keep_awake: true,
  first_weight_help: null,
  readiness: true,
  seen_whats_new: false,
  bar_weight: 20,
  smallest_plate: 1.25,
};

export const WORKOUT: Workout = {
  id: 11,
  performed_on: '2026-12-10',
  source: 'empty',
  started_at: '2026-12-10T10:00:00Z',
  finished_at: null,
  day_name: null,
  feeling: null,
  felt_easier: null,
  note: null,
  break_reason: null,
  server_time: '2026-12-10T10:05:00Z',
  rest: null,
  easier_than_usual: false,
  shortened: false,
  removed: [],
  exercises: [
    {
      id: 21,
      exercise_id: 7,
      name: 'Жим штанги лёжа',
      image: null,
      weight_type: 'total',
      equipment: 'barbell',
      step: 2.5,
      rest_seconds: 150,
      note: 'сиденье на 4',
      replaced_name: null,
      replace_reason: null,
      plan: { scheme: 'straight', sets: 3, reps_low: 8, reps_high: 12 },
      suggestion: null,
      recent: [],
      sets: [],
      planned: [
        { weight: 40, reps: 10, type: 'work' },
        { weight: 40, reps: 9, type: 'work' },
      ],
      adjustment: null,
      pain: null,
      pain_today: false,
      caution_note: null,
      lighter_weight: null,
    },
  ],
};
