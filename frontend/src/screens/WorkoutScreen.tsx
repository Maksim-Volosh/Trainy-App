import { useCallback, useEffect, useRef, useState } from 'react';

import {
  addSet,
  addWorkoutExercise,
  deleteSet,
  deleteWorkout,
  finishWorkout,
  getSettings,
  getWorkout,
  removeWorkoutExercise,
  reorderWorkout,
  replaceWorkoutExercise,
  saveWorkoutDetails,
  updateSet,
  type ExerciseSummary,
  type Workout,
  type WorkoutDetails,
  type WorkoutExercise,
} from '../api/client';
import { Chips, LoadError, Skeleton } from '../components';
import { formatClock, formatDate } from '../format';
import { t } from '../i18n';
import { confirm, haptic } from '../telegram';
import { useLoad } from '../useLoad';
import { ExerciseBlock, type ExerciseActions } from './ExerciseBlock';
import { clockOffset } from './rest';
import { RestBar } from './RestBar';
import { useNow } from './useNow';

export const FEELINGS = ['😫', '😕', '😐', '🙂', '😄'];
const FEELING_VALUES = [1, 2, 3, 4, 5];

export function detailsOf(workout: Workout): WorkoutDetails {
  const { feeling, felt_easier, note, break_reason } = workout;
  return { feeling, felt_easier, note, break_reason };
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

  if (!state) return loadFailed ? <LoadError onRetry={load} /> : <Skeleton />;

  const { workout, offset } = state;
  const active = workout.finished_at === null && workout.source !== 'import';
  const details = (change: Partial<WorkoutDetails>) =>
    void run(() => saveWorkoutDetails(id, { ...detailsOf(workout), ...change }));

  const actionsFor = (item: WorkoutExercise, index: number): ExerciseActions => ({
    log: async (values, nextIsDrop, key) => {
      const stored = await run(() =>
        addSet(id, item.id, { ...values, client_key: key, rest: !nextIsDrop }),
      );
      if (stored && settings.data?.vibration) haptic('tap');
      return stored;
    },
    update: (setId, values) => void run(() => updateSet(id, setId, values)),
    remove: (setId) => void run(() => deleteSet(id, setId)),
    removeExercise: () => void run(() => removeWorkoutExercise(id, item.id)),
    move: (direction) => {
      const ids = workout.exercises.map((e) => e.id);
      [ids[index], ids[index + direction]] = [ids[index + direction], ids[index]];
      void run(() => reorderWorkout(id, ids));
    },
    replace: (exerciseId, reason) =>
      void run(() => replaceWorkoutExercise(id, item.id, exerciseId, reason)),
    pickReplacement: (reason) =>
      props.onPick(
        (exercise) => void run(() => replaceWorkoutExercise(id, item.id, exercise.id, reason)),
      ),
    open: () => props.onOpenExercise(item.exercise_id),
  });

  const finish = async () => {
    if (!(await confirm(t('workout.finishConfirm')))) return;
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

      {active &&
        (workout.feeling === null || feelingOpen ? (
          <div className="stack">
            <p className="hint">{t('workout.feeling')}</p>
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
          </div>
        ) : (
          <button type="button" className="link" onClick={() => setFeelingOpen(true)}>
            {t('workout.feeling')} {FEELINGS[workout.feeling - 1]}
          </button>
        ))}

      {failed && <p className="error">{t('workout.failed')}</p>}
      {active && workout.exercises.length === 0 && <p className="hint">{t('workout.empty')}</p>}

      {workout.exercises.map((item, index) => (
        <ExerciseBlock
          // A replaced exercise is a new block: what was typed does not carry over.
          key={`${item.id}-${item.exercise_id}`}
          workoutId={id}
          item={item}
          active={active}
          first={index === 0}
          last={index === workout.exercises.length - 1}
          actions={actionsFor(item, index)}
        />
      ))}

      {active && (
        <button
          type="button"
          className="secondary"
          onClick={() =>
            props.onPick((exercise) => void run(() => addWorkoutExercise(id, exercise.id)))
          }
        >
          {t('workout.addExercise')}
        </button>
      )}

      <label>
        {t('workout.note')}
        <textarea
          key={workout.note ?? ''}
          defaultValue={workout.note ?? ''}
          rows={2}
          maxLength={500}
          onBlur={(event) => {
            const note = event.target.value.trim() || null;
            if (note !== workout.note) details({ note });
          }}
        />
      </label>

      {!active && (
        <button type="button" className="secondary danger" onClick={() => void remove()}>
          {t('workout.delete')}
        </button>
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
