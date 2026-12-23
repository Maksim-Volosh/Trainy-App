import { useCallback, useEffect, useRef, useState, type TouchEvent } from 'react';

import {
  addSet,
  addWorkoutExercise,
  restoreExercise,
  deleteSet,
  deleteWorkout,
  finishWorkout,
  getCoachSettings,
  getProfile,
  getProgram,
  getSettings,
  getWorkout,
  listPrograms,
  easeWorkoutExercise,
  removeWorkoutExercise,
  reportPain,
  stopExercise,
  reorderSets,
  reorderWorkout,
  restMore,
  replaceWorkoutExercise,
  saveCoachSettings,
  saveProgram,
  saveWorkoutDetails,
  setSuperset,
  setWarmup,
  skipRest,
  updateSet,
  type ExerciseSummary,
  type Workout,
  type WorkoutDetails,
  type WorkoutExercise,
} from '../api/client';
import { Chips, LoadError, Sheet, Skeleton } from '../components';
import { formatClock, formatDate, today } from '../format';
import { t } from '../i18n';
import { confirm, haptic } from '../telegram';
import { useLoad } from '../useLoad';
import { ExerciseBlock, type ExerciseActions } from './ExerciseBlock';
import { toDraft, toRequest } from './programDraft';
import { clockOffset } from './rest';
import { GymContext } from './plates';
import { takeReplaceRequest } from './replaceRequest';
import { RestBar } from './RestBar';
import { TimedBlock } from './TimedBlock';
import { moved, useDragOrder } from './useDragOrder';
import { useNow } from './useNow';
import { useWakeLock } from './useWakeLock';
import { Icon } from '../icons';
import { ShareButton } from '../ShareButton';
import { workoutCard } from '../share';

export const FEELINGS = ['😫', '😕', '😐', '🙂', '😄'];
const FEELING_VALUES = [1, 2, 3, 4, 5];
/** The workouts the explanation under "could still do" was shown in. */
const HINTED_KEY = 'trainy.reserveHint';
const HINTED_WORKOUTS = 3;

/** The explanation is read in the first few workouts, then it only takes room. */
function reserveHintFor(id: number): boolean {
  const seen = JSON.parse(localStorage.getItem(HINTED_KEY) ?? '[]') as number[];
  if (seen.includes(id)) return true;
  if (seen.length >= HINTED_WORKOUTS) return false;
  localStorage.setItem(HINTED_KEY, JSON.stringify([...seen, id]));
  return true;
}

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
  onOpenHistory: (id: number) => void;
  onFinished: (workoutId: number | null) => void;
  onDeleted: () => void;
}

/** A workout this short with this few sets is asked about on finishing. */
const SHORT_MINUTES = 15;
const SHORT_SETS = 3;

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
  const [shortOpen, setShortOpen] = useState(false);
  const [emptyOpen, setEmptyOpen] = useState(false);
  // The workout exercise on the screen; null until the user turns the page.
  const [chosen, setChosen] = useState<number | null>(null);
  const reordered = useRef(false);
  const [replacing] = useState(takeReplaceRequest);
  const touch = useRef<{ x: number; y: number }>(undefined);
  const queue = useRef<Promise<unknown>>(Promise.resolve());
  const settings = useLoad(useCallback(() => getSettings(), []));
  const { data: coach, reload: reloadCoach } = useLoad(useCallback(() => getCoachSettings(), []));
  const profile = useLoad(useCallback(() => getProfile(), [])).data;
  const running = state !== undefined && state.workout.finished_at === null;
  useWakeLock(running && coach?.keep_awake === true);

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

  const dragExercise = useDragOrder((from, to) => {
    const ids = moved(
      (state?.workout.exercises ?? []).map((item) => item.id),
      from,
      to,
    );
    reordered.current = true;
    // Shown in the new order at once; the server's answer confirms it.
    setState(
      (now) =>
        now && {
          ...now,
          workout: {
            ...now.workout,
            exercises: ids.map((one) => now.workout.exercises.find((item) => item.id === one)!),
          },
        },
    );
    void run(() => reorderWorkout(id, ids));
  });

  const load = useCallback(() => {
    void run(() => getWorkout(id)).then((loaded) => setLoadFailed(!loaded));
  }, [id, run]);
  useEffect(() => {
    void version;
    load();
  }, [load, version]);

  // The first exercise with something left to do, until the user chooses one.
  const exercises = state?.workout.exercises ?? [];
  const first =
    exercises.find((item) => item.exercise_id === replacing?.exerciseId) ??
    exercises.find((item) => item.planned.length) ??
    exercises[0];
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
  const add = () =>
    props.onPick(
      (exercise) =>
        void run(async () => {
          const changed = await addWorkoutExercise(id, exercise.id);
          setChosen(changed.exercises.at(-1)?.id ?? null);
          return changed;
        }),
    );

  const partnerOf = (item: WorkoutExercise) =>
    exercises.find((other) => other.id === item.superset?.partner_id);

  const actionsFor = (item: WorkoutExercise): ExerciseActions => ({
    log: async (values, nextIsDrop, key) => {
      if (settings.data?.vibration) haptic('tap');
      // In a superset the other one is next; a warm-up or a drop set stays here.
      const partner = partnerOf(item);
      const turn = values.type === 'work' || values.type === 'failure';
      if (turn && !nextIsDrop && partner?.planned.length) {
        setChosen(partner.id);
        window.scrollTo?.(0, 0);
      }
      return run(() => addSet(id, item.id, { ...values, client_key: key, rest: !nextIsDrop }));
    },
    update: (setId, values) => void run(() => updateSet(id, setId, values)),
    remove: (setId) => run(() => deleteSet(id, setId)),
    reorder: (ids) => void run(() => reorderSets(id, item.id, ids)),
    restMore: () => void run(() => restMore(id, item.id)),
    reportPain: (area) =>
      run(async () => {
        await reportPain({
          area,
          exercise_id: item.exercise_id,
          workout_id: id,
          today: today(),
        });
        return getWorkout(id);
      }),
    stop: (reason) => {
      // With nothing but a warm-up the exercise leaves the workout.
      if (item.sets.every((set) => set.type === 'warmup')) setChosen(null);
      void run(() => stopExercise(id, item.id, reason));
    },
    removeExercise: (reason) => {
      setChosen(null);
      void run(() => removeWorkoutExercise(id, item.id, reason));
    },
    warmup: (mode) => void run(() => setWarmup(id, item.id, mode)),
    ease: (reason, newSets) => void run(() => easeWorkoutExercise(id, item.id, reason, newSets)),
    replace: (exerciseId, reason) =>
      void run(() => replaceWorkoutExercise(id, item.id, exerciseId, reason)),
    pickReplacement: (reason) =>
      props.onPick(
        (exercise) => void run(() => replaceWorkoutExercise(id, item.id, exercise.id, reason)),
      ),
    skipRest: () => {
      if (workout.rest) void run(() => skipRest().then(() => getWorkout(id)));
    },
    superset: (withNext) => void run(() => setSuperset(id, item.id, withNext)),
    reload: load,
    open: () => props.onOpenExercise(item.exercise_id),
    history: () => props.onOpenHistory(item.exercise_id),
  });

  const complete = async () => {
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

  const recorded = exercises.reduce((sum, item) => sum + item.sets.length, 0);
  const finish = async () => {
    const started = workout.started_at ? Date.parse(workout.started_at) : null;
    const minutes = started === null ? null : (Date.now() + offset - started) / 60_000;
    // An empty workout is not kept: say so instead of asking to finish it.
    if (recorded === 0) {
      setEmptyOpen(true);
      return;
    }
    // Probably opened by mistake or to try things out: ask instead of keeping it quietly.
    if (minutes !== null && minutes < SHORT_MINUTES && recorded < SHORT_SETS) {
      setShortOpen(true);
      return;
    }
    if (await confirm(t('workout.finishConfirm'))) await complete();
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
    // A dragged row ends its gesture here too.
    if (!start || document.body.dataset.dragging) return;
    const x = event.changedTouches[0].clientX - start.x;
    const y = event.changedTouches[0].clientY - start.y;
    if (Math.abs(x) > SWIPE_PIXELS && Math.abs(x) > Math.abs(y) * 2) show(index + (x < 0 ? 1 : -1));
  };

  // A beginner's guess is far off, so by default it is not asked for.
  const askReserve =
    coach !== undefined &&
    profile !== undefined &&
    (coach.reserve_mode === 'always' ||
      (coach.reserve_mode !== 'never' &&
        (settings.data?.reserve ?? true) &&
        profile.experience !== 'beginner'));

  const block = (item: WorkoutExercise, position: number) =>
    item.record_type !== 'weighted' ? (
      <TimedBlock
        key={`${item.id}-${item.exercise_id}`}
        item={item}
        active={active}
        actions={actionsFor(item)}
        onNext={position < exercises.length - 1 ? () => show(position + 1) : undefined}
      />
    ) : (
      <ExerciseBlock
        // A replaced exercise is a new block: what was typed does not carry over.
        key={`${item.id}-${item.exercise_id}`}
        workoutId={id}
        light={workout.light_week}
        item={item}
        partner={partnerOf(item)}
        hasNext={position < exercises.length - 1}
        nearEnd={exercises.length >= 3 && position >= exercises.length - 2}
        fromProgram={workout.source === 'program'}
        pairRest={coach?.pair_rest_seconds ?? null}
        onPairRest={(seconds) => {
          if (!coach) return;
          void saveCoachSettings({ ...coach, pair_rest_seconds: seconds }).then(reloadCoach, () =>
            setFailed(true),
          );
        }}
        active={active}
        askReserve={askReserve}
        beginner={profile?.experience === 'beginner' || profile?.experience === 'up_to_year'}
        reserveHint={askReserve && reserveHintFor(id)}
        actions={actionsFor(item)}
        startReplacing={
          active && item.exercise_id === replacing?.exerciseId ? replacing.reason : undefined
        }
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

  // With no earlier weight anywhere the answer has no increase to hold back.
  const nothingToAdd =
    workout.exercises.length > 0 &&
    workout.exercises.every((item) => item.suggestion?.previous_weight == null);
  // What the answer changes; said in the folded row, so nothing below it moves.
  const felt =
    coach?.readiness === false
      ? t('workout.feelingStored')
      : workout.feeling !== null && workout.feeling <= 2 && coach?.readiness
        ? t('workout.heldToday')
        : nothingToAdd
          ? t('workout.feelingKept')
          : null;
  // One row of one height, before and after the answer.
  const feeling =
    workout.feeling === null || feelingOpen ? (
      <div
        className="feeling"
        title={t(
          coach?.readiness === false
            ? 'stored.only'
            : nothingToAdd
              ? 'workout.feelingFirstHint'
              : 'workout.feelingHint',
        )}
      >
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
        <small>{t('workout.feelingShort')}</small>
      </div>
    ) : (
      <button type="button" className="feeling link" onClick={() => setFeelingOpen(true)}>
        <small>
          {[t('workout.feelingDone', { face: FEELINGS[workout.feeling - 1] }), felt]
            .filter(Boolean)
            .join(' · ')}
        </small>
      </button>
    );

  // Nothing is left of the plan: finishing becomes the main thing to do.
  // Exercises without weight have no plan, so only the others decide this.
  const planned = exercises.filter((item) => item.record_type === 'weighted');
  const allPlanned = planned.length > 0 && planned.every((item) => !item.planned.length);

  const gym = coach ? { bar: coach.bar_weight, smallest: coach.smallest_plate } : null;

  return (
    <GymContext.Provider value={gym}>
      <header className="workout-head">
        <div>
          <h1>{workout.day_name ?? t('workout.title')}</h1>
          <p className="hint">
            {active && workout.started_at ? (
              <Duration startedAt={workout.started_at} offset={offset} />
            ) : (
              formatDate(workout.performed_on)
            )}
            {workout.light_week && ` · ${t('lightWeek.mark')}`}
          </p>
        </div>
        {active && (
          <button
            data-coach="finish"
            type="button"
            className={allPlanned ? undefined : 'secondary'}
            onClick={() => void finish()}
          >
            {t(allPlanned ? 'workout.finishReady' : 'workout.finish')}
          </button>
        )}
      </header>

      {failed && <p className="error">{t('workout.failed')}</p>}
      {active && feeling}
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
              <Icon name="chevronLeft" />
            </button>
            <button type="button" className="pager-list" onClick={() => setListOpen(true)}>
              {t('workout.position', {
                number: `${index + 1}`,
                count: `${exercises.length}`,
              })}
              <Icon name="chevronDown" />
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
              <Icon name="chevronRight" />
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

      {!active && (
        <>
          {note}
          {exercises.some((item) => item.sets.length > 0) && (
            <ShareButton card={workoutCard(workout)} />
          )}
          <button type="button" className="secondary danger" onClick={() => void remove()}>
            {t('workout.delete')}
          </button>
        </>
      )}

      {listOpen && (
        <Sheet title={t('workout.list')} onClose={() => setListOpen(false)}>
          <p className="hint">{t('workout.listHint')}</p>
          <ul className="list order">
            {exercises.map((item, position) => (
              <li key={item.id} {...dragExercise(position)} data-pair={item.superset?.position}>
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
                  <span className="grip">
                    <Icon name="grip" />
                  </span>
                </button>
              </li>
            ))}
          </ul>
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
          {active && workout.removed.length > 0 && (
            <>
              <h2>{t('workout.removed')}</h2>
              {workout.removed.map((item) => (
                <div key={item.exercise_id} className="row">
                  <p className="hint">{item.name}</p>
                  <button
                    type="button"
                    className="secondary"
                    aria-label={`${t('workout.restore')}: ${item.name}`}
                    onClick={() => void run(() => restoreExercise(id, item.exercise_id))}
                  >
                    {t('workout.restore')}
                  </button>
                </div>
              ))}
            </>
          )}
          {note}
        </Sheet>
      )}

      {emptyOpen && (
        <Sheet title={t('workout.noSets')} onClose={() => setEmptyOpen(false)}>
          <p className="hint">{t('workout.noSetsText')}</p>
          <button type="button" className="choice" onClick={() => setEmptyOpen(false)}>
            <strong>{t('workout.noSetsStay')}</strong>
          </button>
          <button
            type="button"
            className="choice"
            onClick={() => {
              setEmptyOpen(false);
              void complete();
            }}
          >
            <strong>{t('workout.shortDelete')}</strong>
          </button>
        </Sheet>
      )}

      {shortOpen && (
        <Sheet title={t('workout.short')} onClose={() => setShortOpen(false)}>
          <p className="hint">{t('workout.shortText')}</p>
          <button
            type="button"
            className="choice"
            onClick={() => {
              setShortOpen(false);
              void complete();
            }}
          >
            <strong>{t('workout.shortKeep')}</strong>
            <small>{t('workout.shortKeepHint')}</small>
          </button>
          <button
            type="button"
            className="choice"
            onClick={() => {
              setShortOpen(false);
              void run(() => deleteWorkout(id)).then((done) => done && onDeleted());
            }}
          >
            <strong>{t('workout.shortDelete')}</strong>
            <small>{t('workout.shortDeleteHint')}</small>
          </button>
        </Sheet>
      )}

      {active && workout.rest && (
        <RestBar
          rest={workout.rest}
          clockOffsetMs={offset}
          vibration={settings.data?.vibration ?? true}
          onChanged={() => void run(() => getWorkout(id))}
        />
      )}
    </GymContext.Provider>
  );
}
