import { useCallback, useEffect, useRef, useState, type TouchEvent } from 'react';

import {
  addSet,
  addWorkoutExercise,
  deleteSet,
  deleteWorkout,
  finishWorkout,
  getProgram,
  getSettings,
  getWorkout,
  listPrograms,
  removeWorkoutExercise,
  reorderWorkout,
  replaceWorkoutExercise,
  saveProgram,
  saveWorkoutDetails,
  skipRest,
  updateSet,
  type ExerciseSummary,
  type Workout,
  type WorkoutDetails,
  type WorkoutExercise,
} from '../api/client';
import { Chips, LoadError, Sheet, Skeleton } from '../components';
import { formatClock, formatDate } from '../format';
import { t } from '../i18n';
import { confirm, haptic } from '../telegram';
import { useLoad } from '../useLoad';
import { ExerciseBlock, type ExerciseActions } from './ExerciseBlock';
import { toDraft, toRequest } from './programDraft';
import { clockOffset } from './rest';
import { RestBar } from './RestBar';
import { useNow } from './useNow';

export const FEELINGS = ['😫', '😕', '😐', '🙂', '😄'];
const FEELING_VALUES = [1, 2, 3, 4, 5];
/** A shorter or steeper movement of a finger is scrolling, not turning the page. */
const SWIPE_PIXELS = 70;

export function detailsOf(workout: Workout): WorkoutDetails {
  const { feeling, felt_easier, note, break_reason } = workout;
  return { feeling, felt_easier, note, break_reason };
}

/** Writes the order of today's exercises into the day of the active program. */
async function rememberOrder(workout: Workout): Promise<void> {
  const active = (await listPrograms()).find((program) => program.is_active);
  if (!active) return;
  const draft = toDraft(await getProgram(active.id));
  const day = draft.days.find((item) => item.name === workout.day_name);
  if (!day) return;
  const order = workout.exercises.map((item) => item.exercise_id);
  const place = (id: number) => (order.includes(id) ? order.indexOf(id) : order.length);
  day.items.sort((a, b) => place(a.exercise_id) - place(b.exercise_id));
  await saveProgram(active.id, toRequest(draft));
}

interface Props {
  id: number;
  version: number;
  onPick: (onPick: (exercise: ExerciseSummary) => void) => void;
  onOpenExercise: (id: number) => void;
  onFinished: (workoutId: number | null) => void;
  onDeleted: () => void;
}

function Duration({ startedAt, offset }: { startedAt: string; offset: number }) {
  const now = useNow(1000);
  return (
    <span className="duration">{formatClock((now + offset - Date.parse(startedAt)) / 1000)}</span>
  );
}

export function WorkoutScreen(props: Props) {
  const { id, version, onDeleted } = props;
  const [state, setState] = useState<{ workout: Workout; offset: number }>();
  const [loadFailed, setLoadFailed] = useState(false);
  const [failed, setFailed] = useState(false);
  const [feelingOpen, setFeelingOpen] = useState(false);
  const [listOpen, setListOpen] = useState(false);
  // The workout exercise on the screen; null until the user turns the page.
  const [chosen, setChosen] = useState<number | null>(null);
  const reordered = useRef(false);
  const touch = useRef<{ x: number; y: number }>(undefined);
  const queue = useRef<Promise<unknown>>(Promise.resolve());
  const settings = useLoad(useCallback(() => getSettings(), []));

  /** Requests go one after another, so an older answer never replaces a newer one. */
  const run = useCallback(
    (request: () => Promise<Workout | null | void>): Promise<boolean> => {
      const result = queue.current.then(async () => {
        try {
          const workout = await request();
          if (workout === null) onDeleted();
          else if (workout) {
            setState({ workout, offset: clockOffset(workout.server_time, Date.now()) });
          }
          setFailed(false);
          return true;
        } catch {
          setFailed(true);
          return false;
        }
      });
      queue.current = result;
      return result;
    },
    [onDeleted],
  );

  const load = useCallback(() => {
    void run(() => getWorkout(id)).then((loaded) => setLoadFailed(!loaded));
  }, [id, run]);
  useEffect(() => {
    void version;
    load();
  }, [load, version]);

  // The first exercise with something left to do, until the user chooses one.
  const exercises = state?.workout.exercises ?? [];
  const first = exercises.find((item) => item.planned.length) ?? exercises[0];
  // Kept once picked, so recording the last set does not turn the page by itself.
  if (chosen === null && first) setChosen(first.id);

  if (!state) return loadFailed ? <LoadError onRetry={load} /> : <Skeleton />;

  const { workout, offset } = state;
  const active = workout.finished_at === null && workout.source !== 'import';
  const details = (change: Partial<WorkoutDetails>) =>
    void run(() => saveWorkoutDetails(id, { ...detailsOf(workout), ...change }));
  const index = Math.max(
    0,
    exercises.findIndex((item) => item.id === (chosen ?? first?.id)),
  );
  const show = (position: number) => {
    const item = exercises[position];
    if (!item) return;
    setChosen(item.id);
    window.scrollTo?.(0, 0);
  };
  const move = (position: number, direction: -1 | 1) => {
    const ids = exercises.map((item) => item.id);
    [ids[position], ids[position + direction]] = [ids[position + direction], ids[position]];
    reordered.current = true;
    void run(() => reorderWorkout(id, ids));
  };
  const add = () =>
    props.onPick(
      (exercise) =>
        void run(async () => {
          const changed = await addWorkoutExercise(id, exercise.id);
          setChosen(changed.exercises.at(-1)?.id ?? null);
          return changed;
        }),
    );

  const actionsFor = (item: WorkoutExercise): ExerciseActions => ({
    log: async (values, nextIsDrop, key) => {
      if (settings.data?.vibration) haptic('tap');
      return run(() => addSet(id, item.id, { ...values, client_key: key, rest: !nextIsDrop }));
    },
    update: (setId, values) => void run(() => updateSet(id, setId, values)),
    remove: (setId) => void run(() => deleteSet(id, setId)),
    removeExercise: () => {
      setChosen(null);
      void run(() => removeWorkoutExercise(id, item.id));
    },
    replace: (exerciseId, reason) =>
      void run(() => replaceWorkoutExercise(id, item.id, exerciseId, reason)),
    pickReplacement: (reason) =>
      props.onPick(
        (exercise) => void run(() => replaceWorkoutExercise(id, item.id, exercise.id, reason)),
      ),
    skipRest: () => {
      if (workout.rest) void run(() => skipRest().then(() => getWorkout(id)));
    },
    reload: load,
    open: () => props.onOpenExercise(item.exercise_id),
  });

  const finish = async () => {
    if (!(await confirm(t('workout.finishConfirm')))) return;
    if (
      reordered.current &&
      workout.source === 'program' &&
      (await confirm(t('workout.rememberOrder')))
    ) {
      await rememberOrder(workout).catch(() => undefined);
    }
    let kept: number | null = null;
    const done = await run(async () => {
      kept = (await finishWorkout(id))?.id ?? null;
    });
    if (done) props.onFinished(kept);
  };

  const remove = async () => {
    if (!(await confirm(t('workout.deleteConfirm')))) return;
    if (await run(() => deleteWorkout(id))) onDeleted();
  };

  const swipeStart = (event: TouchEvent) => {
    const target = event.target as HTMLElement;
    touch.current = target.closest('input, textarea, .backdrop')
      ? undefined
      : { x: event.touches[0].clientX, y: event.touches[0].clientY };
  };
  const swipeEnd = (event: TouchEvent) => {
    const start = touch.current;
    if (!start) return;
    const x = event.changedTouches[0].clientX - start.x;
    const y = event.changedTouches[0].clientY - start.y;
    if (Math.abs(x) > SWIPE_PIXELS && Math.abs(x) > Math.abs(y) * 2) show(index + (x < 0 ? 1 : -1));
  };

  const block = (item: WorkoutExercise, position: number) => (
    <ExerciseBlock
      // A replaced exercise is a new block: what was typed does not carry over.
      key={`${item.id}-${item.exercise_id}`}
      workoutId={id}
      item={item}
      active={active}
      askReserve={settings.data?.reserve ?? true}
      actions={actionsFor(item)}
      onNext={position < exercises.length - 1 ? () => show(position + 1) : undefined}
    />
  );

  const note = (
    <label>
      {t('workout.note')}
      <textarea
        key={workout.note ?? ''}
        defaultValue={workout.note ?? ''}
        rows={2}
        maxLength={500}
        onBlur={(event) => {
          const value = event.target.value.trim() || null;
          if (value !== workout.note) details({ note: value });
        }}
      />
    </label>
  );

  return (
    <>
      <header className="workout-head">
        <div>
          <h1>{workout.day_name ?? t('workout.title')}</h1>
          <p className="hint">
            {active && workout.started_at ? (
              <Duration startedAt={workout.started_at} offset={offset} />
            ) : (
              formatDate(workout.performed_on)
            )}
          </p>
        </div>
        {active && (
          <button data-coach="finish" type="button" onClick={() => void finish()}>
            {t('workout.finish')}
          </button>
        )}
      </header>

      {failed && <p className="error">{t('workout.failed')}</p>}
      {active && exercises.length === 0 && (
        <>
          <p className="hint">{t('workout.empty')}</p>
          <button type="button" onClick={add}>
            {t('workout.addExercise')}
          </button>
        </>
      )}

      {active && exercises.length > 0 && (
        <>
          <nav className="pager" data-coach="pager">
            <button
              type="button"
              className="secondary"
              aria-label={t('workout.previousExercise')}
              disabled={index === 0}
              onClick={() => show(index - 1)}
            >
              ‹
            </button>
            <button type="button" className="pager-list" onClick={() => setListOpen(true)}>
              {t('workout.position', {
                number: `${index + 1}`,
                count: `${exercises.length}`,
              })}
              <span className="dots">
                {exercises.map((item, position) => (
                  <i
                    key={item.id}
                    className={
                      position === index
                        ? 'now'
                        : item.sets.length && !item.planned.length
                          ? 'done'
                          : undefined
                    }
                  />
                ))}
              </span>
            </button>
            <button
              type="button"
              className="secondary"
              aria-label={t('workout.nextExercise')}
              disabled={index === exercises.length - 1}
              onClick={() => show(index + 1)}
            >
              ›
            </button>
          </nav>
          {/* All stay mounted, so turning the page keeps what was typed. */}
          <div onTouchStart={swipeStart} onTouchEnd={swipeEnd}>
            {exercises.map((item, position) => (
              <div key={item.id} hidden={position !== index}>
                {block(item, position)}
              </div>
            ))}
          </div>
        </>
      )}

      {!active && exercises.map(block)}

      {active &&
        (feelingOpen ? (
          <div className="stack">
            <p>{t('workout.feeling')}</p>
            <Chips
              name={t('workout.feeling')}
              values={FEELING_VALUES}
              selected={workout.feeling}
              label={(value) => FEELINGS[value - 1]}
              onSelect={(value) => {
                setFeelingOpen(false);
                details({ feeling: value });
              }}
            />
            <small>{t('stored.only')}</small>
          </div>
        ) : (
          <button type="button" className="link" onClick={() => setFeelingOpen(true)}>
            {t('workout.feeling')} {workout.feeling !== null && FEELINGS[workout.feeling - 1]}
          </button>
        ))}

      {!active && (
        <>
          {note}
          <button type="button" className="secondary danger" onClick={() => void remove()}>
            {t('workout.delete')}
          </button>
        </>
      )}

      {listOpen && (
        <Sheet title={t('workout.list')} onClose={() => setListOpen(false)}>
          {exercises.map((item, position) => (
            <div key={item.id} className="order-row">
              <button
                type="button"
                className="choice"
                aria-pressed={position === index}
                onClick={() => {
                  show(position);
                  setListOpen(false);
                }}
              >
                <strong>{item.name}</strong>
                <small>
                  {t('workout.progress', {
                    done: `${item.sets.length}`,
                    all: `${item.sets.length + item.planned.length}`,
                  })}
                </small>
              </button>
              <button
                type="button"
                className="icon"
                aria-label={t('workout.moveUp', { name: item.name })}
                disabled={position === 0}
                onClick={() => move(position, -1)}
              >
                ↑
              </button>
              <button
                type="button"
                className="icon"
                aria-label={t('workout.moveDown', { name: item.name })}
                disabled={position === exercises.length - 1}
                onClick={() => move(position, 1)}
              >
                ↓
              </button>
            </div>
          ))}
          <button
            type="button"
            className="secondary"
            onClick={() => {
              setListOpen(false);
              add();
            }}
          >
            {t('workout.addExercise')}
          </button>
          {note}
        </Sheet>
      )}

      {active && workout.rest && (
        <>
          <div className="restbar-space" />
          <RestBar
            rest={workout.rest}
            clockOffsetMs={offset}
            vibration={settings.data?.vibration ?? true}
            onChanged={() => void run(() => getWorkout(id))}
          />
        </>
      )}
    </>
  );
}
