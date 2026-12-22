// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { today } from './format';
import { Home } from './Home';
import { forgetChoices } from './screens/TodayScreen';
import { COACH, SETTINGS, TODAY, WORKOUT } from './testData';

const SUMMARY = {
  id: 7,
  name: 'Жим гантелей на наклонной скамье',
  primary_muscles: ['chest'],
  equipment: 'dumbbell',
  is_custom: false,
  record_type: 'weighted',
  has_distance: false,
  is_compound: false,
  is_done: false,
  image: null,
};
const CARD = {
  ...SUMMARY,
  name_en: 'Incline Dumbbell Press',
  secondary_muscles: [],
  movement_type: 'horizontal_press',
  is_compound: true,
  images: [],
  technique: ['Опускай гантели к верху груди'],
  technique_mistakes: ['Не разводи локти'],
  technique_tips: ['Держи лопатки сведёнными'],
  slug: null,
  defaults: { step: 2.5, rest_seconds: 150, weight_type: 'per_dumbbell' },
  settings: { step: null, rest_seconds: null, weight_type: null, note: null },
  status: 'holding',
  status_history: [],
  status_since: null,
  working_weight: 22.5,
  best_weight: null,
  best_estimate: null,
  suggestion: {
    weight: 25,
    previous_weight: 22.5,
    next_weight: null,
    reps_low: 8,
    reps_high: 12,
    sets: 3,
    scheme: 'straight',
    lead_ins: [],
    reasons: [
      {
        rule: 'double_progression',
        code: 'top_reached',
        weight: 25,
        params: { top: '12', step: '2.50' },
      },
    ],
    flags: [],
    options: [],
    main: 'top_reached',
    would_be: null,
    limit: null,
  },
  history: [
    {
      performed_on: '2024-11-05',
      sets: [{ type: 'work', weight: 22.5, reps: 10, note: 'previous record' }],
    },
  ],
};
const PREVIEW = {
  id: 3,
  filename: 'export.csv',
  workouts: 2,
  sets: 5,
  skipped_lines: 0,
  first_day: '2024-11-05',
  last_day: '2024-11-08',
  matches: [
    { name: 'Barbell Curl', sets: 4, exercise_id: 7, confidence: 'exact' },
    { name: 'Мой тренажёр', sets: 1, exercise_id: null, confidence: 'none' },
  ],
};
const REPORT = { added_workouts: 2, added_sets: 5, duplicate_sets: 0, created_exercises: 1 };

const WEEKS = [{ start: '2026-11-02', workouts: 2 }];

const requests: { method: string; url: string; body: unknown }[] = [];
let createStatus = 201;

beforeEach(() => {
  forgetChoices();
  requests.length = 0;
  createStatus = 201;
  window.scrollTo = vi.fn();
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    if (url.startsWith('/api/templates/catalog')) return Promise.resolve(new Response('[]'));
    const method = init.method ?? 'GET';
    requests.push({ method, url, body: init.body && JSON.parse(init.body as string) });
    if (url === '/api/rest/seen') return Promise.resolve(new Response(null, { status: 204 }));
    if (url === '/api/settings') return Promise.resolve(new Response(JSON.stringify(SETTINGS)));
    if (url === '/api/profile') {
      return Promise.resolve(new Response(JSON.stringify({ exercises_with_history: 0 })));
    }
    if (method === 'PUT') return Promise.resolve(new Response(null, { status: 204 }));
    if (url === '/api/imports/pending') {
      return Promise.resolve(new Response(JSON.stringify(PREVIEW)));
    }
    if (url.endsWith('/apply')) return Promise.resolve(new Response(JSON.stringify(REPORT)));
    if (method === 'POST') {
      return Promise.resolve(new Response(JSON.stringify({ id: 7 }), { status: createStatus }));
    }
    if (url.startsWith('/api/progress')) {
      return Promise.resolve(
        new Response(
          JSON.stringify({ weeks: WEEKS, exercises: [], stage_start: null, reasons: [] }),
        ),
      );
    }
    const body = url.startsWith('/api/today')
      ? TODAY
      : url === '/api/workouts/current'
        ? null
        : url.startsWith('/api/exercises?')
          ? [SUMMARY]
          : CARD;
    return Promise.resolve(new Response(JSON.stringify(body)));
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function openList() {
  render(
    <Home
      user={{ first_name: 'Макс', is_admin: false, consent_required: false, consent_version: 'x' }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Программы' }));
  fireEvent.click(await screen.findByText('Библиотека упражнений'));
  return screen.findByText(SUMMARY.name);
}

test('searches the library with the typed text', async () => {
  await openList();
  fireEvent.change(screen.getByLabelText('Поиск'), { target: { value: 'жим' } });
  await vi.waitFor(() => expect(requests.at(-1)?.url).toBe('/api/exercises?q=%D0%B6%D0%B8%D0%BC'));
});

test('opens a card and saves personal settings', async () => {
  fireEvent.click(await openList());
  expect(await screen.findByText('Опускай гантели к верху груди')).toBeTruthy();

  fireEvent.change(screen.getByLabelText('Шаг веса, кг'), { target: { value: '1,25' } });
  fireEvent.click(screen.getByText('Сохранить'));

  // The card is left once the settings are stored, and the screen says so.
  expect(await screen.findByRole('status')).toBeTruthy();
  expect(screen.getByRole('status').textContent).toContain('Сохранено');
  await vi.waitFor(() => expect(screen.queryByText('Опускай гантели к верху груди')).toBeNull());
  expect(requests.find((r) => r.method === 'PUT')).toEqual({
    method: 'PUT',
    url: '/api/exercises/7/settings',
    body: { step: 1.25, rest_seconds: null, weight_type: null, note: null, last_set_rest: null },
  });
});

test('creates an own exercise and explains a duplicate name', async () => {
  await openList();
  fireEvent.click(screen.getByText('Своё упражнение'));

  fireEvent.click(screen.getByText('Сохранить'));
  expect(screen.getByText('Нужны название и хотя бы одна основная мышца.')).toBeTruthy();

  fireEvent.change(screen.getByLabelText('Название'), { target: { value: 'Моя тяга' } });
  const chip = screen
    .getAllByText('Широчайшие', { selector: 'button' })
    .find((button) => !button.closest('.scroll'))!;
  fireEvent.click(chip);
  createStatus = 409;
  fireEvent.click(screen.getByText('Сохранить'));
  expect(await screen.findByText('Упражнение с таким названием уже есть.')).toBeTruthy();

  createStatus = 201;
  fireEvent.click(screen.getByText('Сохранить'));
  expect(await screen.findByText('Техника выполнения')).toBeTruthy();
});

test('shows recent workouts on the card', async () => {
  fireEvent.click(await openList());
  expect(await screen.findByText('22,5 кг × 10')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Заметка к подходу' }));
  expect(screen.getByText('previous record')).toBeTruthy();
});

test('imports the pending file with the confirmed choices', async () => {
  render(
    <Home
      user={{ first_name: 'Макс', is_admin: false, consent_required: false, consent_version: 'x' }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Профиль' }));
  fireEvent.click(await screen.findByText('Импорт из другого приложения'));

  fireEvent.click(await screen.findByText('Загрузить'));

  expect(await screen.findByText('Добавлено подходов: 5')).toBeTruthy();
  expect(requests.find((r) => r.url.endsWith('/apply'))?.body).toEqual({
    choices: [
      { name: 'Barbell Curl', exercise_id: 7 },
      { name: 'Мой тренажёр', exercise_id: null },
    ],
  });
});

test('explains the suggested weight', async () => {
  fireEvent.click(await openList());
  expect(await screen.findByText('25 кг × 8')).toBeTruthy();

  fireEvent.click(screen.getByText('Почему?'));

  // Every set of the past workout has a line of its own.
  expect(document.querySelector('.past li')?.textContent).toBe('122,5 кг × 10');
  expect(
    screen.getByText(
      'В прошлый раз все подходы дошли до 12. Прибавляем 2,5 кг: начни с 8 повторений и набирай. Первые одна-две тренировки может выходить меньше 8, это нормально.',
    ),
  ).toBeTruthy();
});

test('shows the chosen day of the calendar and skips a planned workout', async () => {
  const sent: unknown[] = [];
  const planned = { on: today(), day_id: 1, day_name: 'День А', original_date: today() };
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    if (url.startsWith('/api/templates/catalog')) return Promise.resolve(new Response('[]'));
    const respond = (data: unknown) => Promise.resolve(new Response(JSON.stringify(data)));
    if (url === '/api/plan' && init.method === 'PUT') {
      sent.push(JSON.parse(init.body as string));
      return Promise.resolve(new Response(null, { status: 204 }));
    }
    if (url.startsWith('/api/plan')) return respond(sent.length ? [] : [planned]);
    if (url === '/api/history') return respond([]);
    if (url.startsWith('/api/progress'))
      return respond({ weeks: WEEKS, exercises: [], stage_start: null, reasons: [] });
    if (url.startsWith('/api/today')) return respond(TODAY);
    return respond(null);
  });
  render(
    <Home
      user={{ first_name: 'Макс', is_admin: false, consent_required: false, consent_version: 'x' }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Прогресс' }));
  fireEvent.click(screen.getByRole('button', { name: 'Календарь' }));
  // Without a chosen day the past workouts are listed; today is chosen by a tap.
  expect(await screen.findByText('Прошлые тренировки')).toBeTruthy();
  await vi.waitFor(() => expect(document.querySelector('.date.planned')).not.toBeNull());
  fireEvent.click(document.querySelector<HTMLElement>('.date.now')!);

  fireEvent.click(await screen.findByText('Пропустить'));

  await vi.waitFor(() => expect(screen.queryByText('День А')).toBeNull());
  expect(sent).toEqual([{ day_id: 1, original_date: today(), moved_to: null, reason: null }]);
});

test('on a rest day offers a day and asks whether it counts for its date', async () => {
  const later = '2099-01-02';
  const planned = { on: later, day_id: 5, day_name: 'День 3', original_date: later };
  const day = {
    id: 5,
    name: 'День 3',
    number: 3,
    total: 3,
    minutes: 40,
    exercises: [],
    ask_break_reason: false,
    can_report: true,
  };
  const sent: { url: string; body: unknown }[] = [];
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    if (url.startsWith('/api/templates/catalog')) return Promise.resolve(new Response('[]'));
    const respond = (data: unknown) => Promise.resolve(new Response(JSON.stringify(data)));
    if (init.method !== 'GET') {
      sent.push({ url, body: init.body ? JSON.parse(init.body as string) : null });
      return respond({ id: 1 });
    }
    if (url.startsWith('/api/today')) {
      return respond({
        ...TODAY,
        program_name: 'Фулбади',
        days: [{ id: 5, name: 'День 3', planned }],
        day,
        rest_day: true,
      });
    }
    return respond(null);
  });
  render(
    <Home
      user={
        {
          first_name: 'Макс',
          is_admin: false,
          consent_required: false,
          consent_version: 'x',
        } as never
      }
    />,
  );

  expect(await screen.findByText('Сегодня отдых')).toBeTruthy();
  expect(screen.queryByText('Начать')).toBeNull();

  fireEvent.click(screen.getByText('День 3'));
  fireEvent.click(await screen.findByText('Начать'));
  fireEvent.click(screen.getByText('Засчитать за неё'));

  await vi.waitFor(() => expect(sent.map((r) => r.url)).toContain('/api/workouts'));
  const change = sent.find((r) => r.url === '/api/plan');
  expect(change?.body).toMatchObject({ day_id: 5, original_date: later, moved_to: today() });
});

test('a chosen day stays after an exercise card is opened and left with the back button', async () => {
  const planned = { on: '2099-01-02', day_id: 5, day_name: 'День 3', original_date: '2099-01-02' };
  const row = {
    exercise_id: 7,
    name: 'Жим штанги лёжа',
    pain: false,
    record_close: false,
    stall: null,
    stall_since: null,
    suggestion: {
      weight: 60,
      reps_low: 8,
      reps_high: 12,
      sets: 3,
      reasons: [],
      flags: [],
      would_be: null,
    },
  };
  const day = {
    id: 5,
    name: 'День 3',
    number: 3,
    total: 3,
    minutes: 40,
    exercises: [row],
    ask_break_reason: false,
    can_report: true,
  };
  // Telegram passes a press to every handler: the hidden Today screen must not answer it.
  const handlers = new Set<() => void>();
  window.Telegram = {
    WebApp: {
      BackButton: {
        onClick: (handler: () => void) => handlers.add(handler),
        offClick: (handler: () => void) => handlers.delete(handler),
        show: () => {},
        hide: () => {},
      },
    },
  } as never;
  vi.stubGlobal('fetch', (url: string) =>
    Promise.resolve(
      new Response(
        JSON.stringify(
          url.startsWith('/api/today')
            ? {
                ...TODAY,
                program_name: 'Фулбади',
                days: [{ id: 5, name: 'День 3', planned }],
                day,
                rest_day: true,
              }
            : url.startsWith('/api/templates/catalog')
              ? []
              : null,
        ),
      ),
    ),
  );
  render(
    <Home
      user={
        {
          first_name: 'Макс',
          is_admin: false,
          consent_required: false,
          consent_version: 'x',
        } as never
      }
    />,
  );
  fireEvent.click(await screen.findByText('День 3'));
  fireEvent.click(await screen.findByText('Жим штанги лёжа'));
  await act(() => new Promise((resolve) => setTimeout(resolve, 450)));
  act(() => [...handlers].forEach((handler) => handler()));

  expect(await screen.findByText('Начать')).toBeTruthy();
  expect(screen.queryByText('Сегодня отдых')).toBeNull();
  delete (window as { Telegram?: unknown }).Telegram;
});

test.each([
  [true, 'Тебя не было'],
  [false, 'Другая тренировка'],
])('takes the answer about a pause (asked: %s)', async (asked, opener) => {
  const day = {
    id: 5,
    name: 'День 3',
    number: 1,
    total: 1,
    minutes: 40,
    exercises: [],
    ask_break_reason: asked,
    can_report: true,
  };
  const urls: string[] = [];
  vi.stubGlobal('fetch', (url: string) => {
    if (url.startsWith('/api/templates/catalog')) return Promise.resolve(new Response('[]'));
    urls.push(url);
    const data = url.startsWith('/api/today')
      ? { ...TODAY, program_name: 'Фулбади', days: [{ id: 5, name: 'День 3', planned: null }], day }
      : null;
    return Promise.resolve(new Response(JSON.stringify(data)));
  });
  render(
    <Home
      user={
        {
          first_name: 'Макс',
          is_admin: false,
          consent_required: false,
          consent_version: 'x',
        } as never
      }
    />,
  );

  const found = await screen.findByText(opener, { exact: false });
  if (!asked) {
    fireEvent.click(found);
    fireEvent.click(screen.getByText('Болел или что-то болит'));
  }
  fireEvent.click(screen.getByText('Что-то болит'));
  fireEvent.click(screen.getByRole('button', { name: 'Плечо' }));

  await vi.waitFor(() => expect(urls.some((u) => u.includes('break_reason=injury'))).toBe(true));
});

test('has four tabs, and the week line of today opens the week of the progress', async () => {
  vi.stubGlobal('fetch', (url: string) => {
    if (url.startsWith('/api/templates/catalog')) return Promise.resolve(new Response('[]'));
    const muscle = { muscle: 'chest', sets: 4, planned: 10, target: null, sources: [] };
    const data = url.startsWith('/api/today')
      ? { ...TODAY, muscles: [muscle] }
      : url.startsWith('/api/progress/muscles')
        ? { weeks: [], muscles: [] }
        : url.startsWith('/api/progress')
          ? { weeks: WEEKS, exercises: [], stage_start: null, reasons: [] }
          : null;
    return Promise.resolve(new Response(JSON.stringify(data)));
  });
  render(
    <Home
      user={{ first_name: 'Макс', is_admin: false, consent_required: false, consent_version: 'x' }}
    />,
  );

  expect([...document.querySelectorAll('.tabbar button')].map((b) => b.textContent)).toEqual([
    'Сегодня',
    'Прогресс',
    'Программы',
    'Профиль',
  ]);
  fireEvent.click(await screen.findByText('За неделю: 4 из 10 подходов'));

  expect((await screen.findByRole('button', { name: 'Мышцы' })).getAttribute('aria-pressed')).toBe(
    'true',
  );
  fireEvent.click(screen.getByRole('button', { name: 'Упражнения' }));
  expect(screen.getByRole('button', { name: 'Упражнения' }).getAttribute('aria-pressed')).toBe(
    'true',
  );
  expect(screen.queryByText('Библиотека упражнений')).toBeNull();
});

test('keeps the other ways to train in one panel', async () => {
  const day = {
    id: 5,
    name: 'День 3',
    number: 1,
    total: 2,
    minutes: 40,
    usual_minutes: null,
    plan: null,
    exercises: [],
    ask_break_reason: false,
    can_report: false,
  };
  const urls: string[] = [];
  vi.stubGlobal('fetch', (url: string) => {
    if (url.startsWith('/api/templates/catalog')) return Promise.resolve(new Response('[]'));
    urls.push(url);
    const days = [
      { id: 5, name: 'День 3', planned: null },
      { id: 6, name: 'День 4', planned: null },
    ];
    const data = url.startsWith('/api/today')
      ? {
          ...TODAY,
          program_name: 'Фулбади',
          days,
          day,
          // The server tells the day in turn only while another one is chosen by hand.
          due_day_name: url.includes('day_id=6') ? 'День 3' : null,
        }
      : null;
    return Promise.resolve(new Response(JSON.stringify(data)));
  });
  render(
    <Home
      user={{ first_name: 'Макс', is_admin: false, consent_required: false, consent_version: 'x' }}
    />,
  );

  fireEvent.click(await screen.findByText('Другая тренировка'));
  expect(screen.getByText('Пустая тренировка')).toBeTruthy();
  expect(screen.queryByText('Болел или что-то болит')).toBeNull();
  fireEvent.click(screen.getByText('Другой день'));
  fireEvent.click(screen.getByText('День 4'));

  expect(screen.queryByRole('dialog')).toBeNull();
  await vi.waitFor(() => expect(urls.at(-1)).toContain('day_id=6'));

  // While another day is chosen by hand, the screen says which one is in turn.
  expect(await screen.findByText(/По порядку сейчас «День 3», а ты выбрал/)).toBeTruthy();

  // A step to an exercise card and back builds the screen again: the chosen day stays.
  cleanup();
  urls.length = 0;
  render(
    <Home
      user={{ first_name: 'Макс', is_admin: false, consent_required: false, consent_version: 'x' }}
    />,
  );
  await vi.waitFor(() => expect(urls.some((url) => url.includes('day_id=6'))).toBe(true));
});

test('opens a section of the profile and saves a field left by the back button', async () => {
  const sent: unknown[] = [];
  let back = () => {};
  vi.stubGlobal('Telegram', undefined);
  window.Telegram = {
    WebApp: {
      BackButton: {
        onClick: (handler: () => void) => (back = handler),
        offClick: () => {},
        show: () => {},
        hide: () => {},
      },
    },
  } as never;
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    if (url.startsWith('/api/templates/catalog')) return Promise.resolve(new Response('[]'));
    if (init.method === 'PUT') sent.push([url, JSON.parse(init.body as string)]);
    const data =
      url === '/api/settings'
        ? SETTINGS
        : url === '/api/coach-settings'
          ? COACH
          : url === '/api/profile'
            ? { goal: 'muscle', days_per_week: 3 }
            : url.startsWith('/api/today')
              ? TODAY
              : null;
    return Promise.resolve(new Response(JSON.stringify(data)));
  });
  render(
    <Home
      user={{ first_name: 'Макс', is_admin: false, consent_required: false, consent_version: 'x' }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Профиль' }));
  expect(await screen.findByText('набрать мышцы, 3/нед')).toBeTruthy();
  expect(screen.getByText('150 / 90 / 60 с')).toBeTruthy();

  fireEvent.click(screen.getByText('Зал'));
  const bar = await screen.findByLabelText<HTMLInputElement>('Гриф, кг');
  bar.focus();
  fireEvent.change(bar, { target: { value: '15' } });
  act(() => back());

  expect(sent).toEqual([['/api/coach-settings', { ...COACH, bar_weight: 15 }]]);
  expect(await screen.findByText('Что беречь')).toBeTruthy();
  delete (window as { Telegram?: unknown }).Telegram;
});

test('filters the library by kind and by what was done', async () => {
  await openList();
  fireEvent.click(screen.getByText('Фильтры'));
  fireEvent.click(screen.getByText('Базовое'));
  expect(screen.getByText('Показать: 0')).toBeTruthy();
  fireEvent.click(screen.getByText('Показать: 0'));
  expect(screen.getByText(/Ничего не нашлось/)).toBeTruthy();
  fireEvent.click(screen.getByText('Сбросить'));
  expect(screen.getByText('Жим гантелей на наклонной скамье')).toBeTruthy();
});

test('tells the server the time zone of a user who has none, for the weekly summary', async () => {
  const sent: unknown[] = [];
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    if (url.startsWith('/api/templates/catalog')) return Promise.resolve(new Response('[]'));
    if (init.method === 'PUT') sent.push([url, JSON.parse(init.body as string)]);
    const data =
      url === '/api/settings'
        ? SETTINGS
        : url === '/api/coach-settings'
          ? { ...COACH, timezone: null }
          : url === '/api/profile'
            ? { goal: 'muscle', days_per_week: 3 }
            : url.startsWith('/api/today')
              ? TODAY
              : null;
    return Promise.resolve(new Response(JSON.stringify(data)));
  });
  render(
    <Home
      user={{ first_name: 'Макс', is_admin: false, consent_required: false, consent_version: 'x' }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Профиль' }));
  await screen.findByText('набрать мышцы, 3/нед');
  await vi.waitFor(() => expect(sent).toHaveLength(1));
  expect(sent[0]).toMatchObject(['/api/coach-settings', { timezone: expect.any(String) }]);
});

test('a finished workout opens «Сегодня» at once, even past midnight', async () => {
  let finished = false;
  const done = {
    ...WORKOUT,
    performed_on: '2024-01-01',
    started_at: '2026-12-10T08:00:00Z',
    exercises: [
      {
        ...WORKOUT.exercises[0],
        sets: [
          {
            id: 1,
            type: 'work',
            weight: 40,
            reps: 10,
            reps_in_reserve: null,
            note: null,
            record: null,
          },
        ],
      },
    ],
  };
  vi.stubGlobal('confirm', () => true);
  vi.stubGlobal(
    'fetch',
    vi.fn((url: string) => {
      const now = finished ? { ...done, finished_at: '2024-01-02T00:10:00Z' } : done;
      let answer: unknown = null;
      if (url.endsWith('/finish')) {
        finished = true;
        answer = { ...done, finished_at: '2024-01-02T00:10:00Z' };
      } else if (url.includes('progress-changes')) answer = [];
      else if (url.endsWith('/workouts/current')) answer = finished ? null : now;
      else if (/\/workouts\/\d+$/.test(url)) answer = now;
      // The workout belongs to yesterday: the server has nothing done today.
      else if (url === '/api/profile') answer = { experience: null };
      else if (url.startsWith('/api/today')) answer = TODAY;
      else if (url.startsWith('/api/coach-settings')) answer = COACH;
      else if (url.startsWith('/api/settings')) answer = SETTINGS;
      return Promise.resolve(new Response(JSON.stringify(answer)));
    }),
  );
  render(
    <Home
      user={
        {
          first_name: 'Макс',
          is_admin: false,
          consent_required: false,
          consent_version: 'x',
        } as never
      }
    />,
  );

  fireEvent.click(await screen.findByRole('button', { name: /завершить/i }));
  expect(await screen.findByText('Тренировка записана')).toBeTruthy();
  screen.getByLabelText('Заметка к тренировке');
  // The tabs are here: it is «Сегодня», not a screen over it.
  expect(screen.getByRole('button', { name: 'Сегодня' }).getAttribute('aria-current')).toBe('page');
  expect(screen.queryByText('Готово')).toBeNull();
});
