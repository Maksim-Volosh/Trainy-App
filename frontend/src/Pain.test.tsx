// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';

import { type Workout } from './api/client';
import { ru } from './i18n/ru';
import { Adjustments } from './screens/Adjustments';
import { CautionChips, LimitCard, WhatsNew } from './screens/Pain';
import { askToReplace, forgetReplace } from './screens/replaceRequest';
import { WorkoutScreen } from './screens/WorkoutScreen';
import { COACH, SETTINGS, WORKOUT } from './testData';

const requests: { method: string; url: string; body: Record<string, unknown> }[] = [];
let workout: Workout;

beforeEach(() => {
  requests.length = 0;
  workout = structuredClone(WORKOUT);
  localStorage.clear();
  vi.stubGlobal('fetch', (url: string, init: RequestInit) => {
    const method = init.method ?? 'GET';
    const body = init.body ? JSON.parse(init.body as string) : undefined;
    requests.push({ method, url, body });
    const respond = (data: unknown) => Promise.resolve(new Response(JSON.stringify(data)));
    if (url === '/api/settings') return respond(SETTINGS);
    if (url === '/api/coach-settings') return respond(COACH);
    if (url === '/api/profile') return respond({ experience: null });
    if (url.includes('/replacements'))
      return respond([{ id: 9, name: 'Молотки', is_done: true, slug: null, image: null }]);
    return respond(workout);
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const sent = (url: string) => requests.find((r) => r.method !== 'GET' && r.url === url);

function renderWorkout() {
  render(
    <WorkoutScreen
      id={11}
      version={0}
      onPick={() => undefined}
      onOpenExercise={() => undefined}
      onOpenHistory={() => undefined}
      onFinished={() => undefined}
      onDeleted={() => undefined}
    />,
  );
  return screen.findByText('Жим штанги лёжа');
}

test('"it hurts" saves nothing until a way to go on is taken', async () => {
  workout.exercises[0].lighter_weight = 30;
  await renderWorkout();

  fireEvent.click(screen.getByRole('button', { name: 'Болит' }));
  screen.getByText(/Не терпи боль/);
  fireEvent.click(screen.getByRole('button', { name: 'Плечо' }));
  await screen.findByText('Что сделаем сейчас?');

  // A tap out of curiosity leaves no trace.
  expect(sent('/api/limits')).toBeUndefined();
  screen.getByRole('button', { name: /^Заменить Сверху/ });
  screen.getByText('Только если с меньшим весом совсем не больно');
  expect(screen.queryByText(/продолжить/i)).toBeNull();

  fireEvent.click(screen.getByRole('button', { name: /^Сделать легче/ }));
  await vi.waitFor(() =>
    expect(sent('/api/limits')!.body).toMatchObject({ area: 'shoulder', workout_id: 11 }),
  );
  expect((screen.getByLabelText('Вес, кг') as HTMLInputElement).value).toBe('30');
});

test('skipping for pain tells the reason, so the summary does not ask again', async () => {
  await renderWorkout();
  fireEvent.click(screen.getByRole('button', { name: 'Болит' }));
  fireEvent.click(screen.getByRole('button', { name: 'Плечо' }));
  fireEvent.click(await screen.findByRole('button', { name: /^Пропустить/ }));
  await vi.waitFor(() =>
    expect(sent('/api/workouts/11/exercises/21/stop?reason=discomfort')).toBeTruthy(),
  );
});

test('a marked exercise says so in one line', async () => {
  workout.exercises[0].pain = { id: 1, area: 'shoulder', since: '2026-12-01' };
  workout.exercises[0].caution_note = 'bench';
  await renderWorkout();

  screen.getByText('В прошлый раз здесь было неприятно (плечо). Если больно, замени или убери.');
  expect(screen.queryByText('Плечо: хват не шире обычного, лопатки сведены')).toBeNull();
});

test('a watched exercise has a note', async () => {
  workout.exercises[0].caution_note = 'bench';
  await renderWorkout();

  screen.getByText('Плечо: хват не шире обычного, лопатки сведены');
});

test('a knee note has no promise of safety', async () => {
  workout.exercises[0].caution_note = 'knee_squat';
  await renderWorkout();

  screen.getByText(/^Колено: опускайся до удобной глубины/);
  expect(screen.queryByText(/безопасн/i)).toBeNull();
});

test('the question about a sore place takes both answers', async () => {
  const onDone = vi.fn();
  render(
    <LimitCard
      limit={{
        id: 3,
        area: 'shoulder',
        exercise_id: null,
        exercise_name: null,
        since: '2026-12-01',
      }}
      onDone={onDone}
    />,
  );
  screen.getByText('Плечо: как сейчас?');
  screen.getByRole('button', { name: 'Ещё беспокоит' });
  fireEvent.click(screen.getByRole('button', { name: 'Прошло' }));
  await vi.waitFor(() => expect(onDone).toHaveBeenCalled());
  expect(sent('/api/limits/3/answer')!.body).toMatchObject({ answer: 'gone' });
});

test('what is new asks what to take care of', async () => {
  const onDone = vi.fn();
  render(<WhatsNew onDone={onDone} />);
  fireEvent.click(screen.getByRole('button', { name: 'Плечо' }));
  fireEvent.click(screen.getByRole('button', { name: 'Понятно' }));
  await vi.waitFor(() => expect(onDone).toHaveBeenCalled());
  expect(sent('/api/coach-settings')!.body).toMatchObject({
    cautions: ['shoulder'],
    seen_whats_new: true,
  });
});

test('no text promises safety or names a diagnosis', () => {
  expect(Object.values(ru).filter((text) => /безопасн|опасн|диагноз|вредн/i.test(text))).toEqual(
    [],
  );
});

test('a marked exercise can be told it no longer bothers', async () => {
  workout.exercises[0].pain = { id: 7, area: 'shoulder', since: '2026-12-01' };
  await renderWorkout();

  fireEvent.click(screen.getByRole('button', { name: 'Уже не беспокоит' }));
  await vi.waitFor(() =>
    expect(sent('/api/limits/7/answer')!.body).toMatchObject({ answer: 'gone' }),
  );
});

test('a watched place can be left out with its exercises', async () => {
  const onChange = vi.fn();
  render(<CautionChips cautions={['knee']} excluded={[]} onChange={onChange} />);

  fireEvent.click(screen.getByRole('button', { name: 'Не делать совсем' }));
  expect(onChange).toHaveBeenCalledWith({ cautions: ['knee'], excluded: ['knee'] });

  fireEvent.click(screen.getByRole('button', { name: 'Колено' }));
  expect(onChange).toHaveBeenLastCalledWith({ cautions: [], excluded: [] });
});

test('a made program says what it left out and why', () => {
  render(
    <Adjustments
      adjustments={[
        {
          day: 'День А',
          area: 'knee',
          excluded: true,
          removed: 'Приседания со штангой',
          added: 'Сгибания ног лёжа в тренажере',
          reason: 'area',
          muscle: null,
        },
        {
          day: 'День Б',
          area: 'shoulder',
          excluded: false,
          removed: 'Жим стоя',
          added: null,
          reason: 'area',
          muscle: null,
        },
      ]}
    />,
  );

  screen.getByText('Что изменено');
  screen.getByText('Колено: не делать совсем');
  screen.getByText('«Приседания со штангой» заменено на «Сгибания ног лёжа в тренажере»');
  screen.getByText('Замена не нагружает это место');
  screen.getByText('«Жим стоя» убрано');
  expect(screen.queryByText(/безопасн/i)).toBeNull();
});

test('the question about a sore place takes both answers', async () => {
  const onDone = vi.fn();
  render(
    <LimitCard
      limit={{
        id: 3,
        area: 'shoulder',
        exercise_id: null,
        exercise_name: null,
        since: '2026-12-01',
      }}
      onDone={onDone}
    />,
  );
  screen.getByText('Плечо: как сейчас?');
  screen.getByRole('button', { name: 'Ещё беспокоит' });
  fireEvent.click(screen.getByRole('button', { name: 'Прошло' }));
  await vi.waitFor(() => expect(onDone).toHaveBeenCalled());
  expect(sent('/api/limits/3/answer')!.body).toMatchObject({ answer: 'gone' });
});

test('what is new asks what to take care of', async () => {
  const onDone = vi.fn();
  render(<WhatsNew onDone={onDone} />);
  fireEvent.click(screen.getByRole('button', { name: 'Плечо' }));
  fireEvent.click(screen.getByRole('button', { name: 'Понятно' }));
  await vi.waitFor(() => expect(onDone).toHaveBeenCalled());
  expect(sent('/api/coach-settings')!.body).toMatchObject({
    cautions: ['shoulder'],
    seen_whats_new: true,
  });
});

test('no text promises safety or names a diagnosis', () => {
  expect(Object.values(ru).filter((text) => /безопасн|опасн|диагноз|вредн/i.test(text))).toEqual(
    [],
  );
});

test('a marked exercise can be told it no longer bothers', async () => {
  workout.exercises[0].pain = { id: 7, area: 'shoulder', since: '2026-12-01' };
  await renderWorkout();

  fireEvent.click(screen.getByRole('button', { name: 'Уже не беспокоит' }));
  await vi.waitFor(() =>
    expect(sent('/api/limits/7/answer')!.body).toMatchObject({ answer: 'gone' }),
  );
});

test('a watched place can be left out with its exercises', async () => {
  const onChange = vi.fn();
  render(<CautionChips cautions={['knee']} excluded={[]} onChange={onChange} />);

  fireEvent.click(screen.getByRole('button', { name: 'Не делать совсем' }));
  expect(onChange).toHaveBeenCalledWith({ cautions: ['knee'], excluded: ['knee'] });

  fireEvent.click(screen.getByRole('button', { name: 'Колено' }));
  expect(onChange).toHaveBeenLastCalledWith({ cautions: [], excluded: [] });
});

test('a made program says what it left out and why', () => {
  render(
    <Adjustments
      adjustments={[
        {
          day: 'День А',
          area: 'knee',
          excluded: true,
          removed: 'Приседания со штангой',
          added: 'Сгибания ног лёжа в тренажере',
          reason: 'area',
          muscle: null,
        },
        {
          day: 'День Б',
          area: 'shoulder',
          excluded: false,
          removed: 'Жим стоя',
          added: null,
          reason: 'area',
          muscle: null,
        },
      ]}
    />,
  );

  screen.getByText('Что изменено');
  screen.getByText('Колено: не делать совсем');
  screen.getByText('«Приседания со штангой» заменено на «Сгибания ног лёжа в тренажере»');
  screen.getByText('Замена не нагружает это место');
  screen.getByText('«Жим стоя» убрано');
  expect(screen.queryByText(/безопасн/i)).toBeNull();
});

test('the same place watched on several days is said once, with the exercises grouped', () => {
  const swap = (day: string, removed: string) => ({
    day,
    area: 'knee' as const,
    excluded: true,
    removed,
    added: 'Стульчик у стены',
    reason: 'area' as const,
    muscle: null,
  });
  render(
    <Adjustments
      adjustments={[
        swap('День А', 'Приседания со штангой'),
        swap('День Б', 'Жим ногами'),
        swap('День В', 'Болгарские выпады'),
      ]}
    />,
  );

  screen.getByText(
    '«Приседания со штангой», «Жим ногами», «Болгарские выпады» заменено на «Стульчик у стены»',
  );
  expect(screen.getAllByText('Замена не нагружает это место')).toHaveLength(1);
  expect(screen.queryByText(/День А/)).toBeNull();
});

test.each(['discomfort', 'preference'] as const)(
  'replacing asked for on the home screen (%s) goes straight to the choices',
  async (reason) => {
    askToReplace(workout.exercises[0].exercise_id, reason);
    await renderWorkout();

    await screen.findByText('Чем заменим?');
    expect(screen.queryByText('Почему меняем?')).toBeNull();
    fireEvent.click(await screen.findByText('Молотки'));
    await vi.waitFor(() =>
      expect(requests.find((r) => r.method !== 'GET' && r.body?.reason)?.body.reason).toBe(reason),
    );
  },
);

test('a replacement given up on the home screen does not open later', async () => {
  askToReplace(workout.exercises[0].exercise_id, 'discomfort');
  forgetReplace();
  await renderWorkout();
  expect(screen.queryByText('Чем заменим?')).toBeNull();
});
