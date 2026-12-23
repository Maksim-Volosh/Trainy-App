import { useCallback, useEffect, useRef, useState } from 'react';

import {
  getStartPath,
  getWorkout,
  saveWorkoutDetails,
  type StartPath,
  type WorkoutDetails,
} from '../api/client';
import { LoadError, Skeleton } from '../components';
import { RecordMark } from '../RecordMark';
import { formatWeight, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { DoneExercises } from './DoneExercises';
import { ProgressChanges } from './ProgressChanges';
import { SkippedList, WhySkipped } from './Skipped';
import { FeltEasier, WorkoutNote } from './WorkoutDetails';
import { detailsOf } from './WorkoutScreen';
import { Icon } from '../icons';
import { ShareButton } from '../ShareButton';
import { workoutCard } from '../share';

/** The first workouts of a newcomer: what was written down and what comes next. */
function NextStep() {
  const [path, setPath] = useState<StartPath | null>(null);
  useEffect(() => {
    let alive = true;
    getStartPath(today())
      .then((found) => alive && setPath(found))
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, []);
  if (!path?.steps || path.finished || path.own_workouts < 1 || path.own_workouts > 2) return null;
  const key = path.own_workouts === 1 ? 'done.firstWorkout' : 'done.secondWorkout';
  return (
    <div className={path.own_workouts === 1 ? 'card first-win' : 'card'} role="status">
      {path.own_workouts === 1 && <strong>{t('done.firstTitle')}</strong>}
      <p className="hint">{t(key, { count: `${path.workouts_to_review}` })}</p>
    </div>
  );
}

/** What the home screen shows once a workout is finished, and until the end of the day. */
export function DoneToday({ id, version = 0 }: { id: number; version?: number }) {
  const load = useCallback(() => {
    void version;
    return getWorkout(id);
  }, [id, version]);
  const { data: workout, error, reload, replace } = useLoad(load);
  // Everything changed here goes with every request: the note and the answer may be sent at once.
  const changed = useRef<Partial<WorkoutDetails>>({});
  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!workout) return <Skeleton />;

  const save = async (change: Partial<WorkoutDetails>) => {
    changed.current = { ...changed.current, ...change };
    replace(await saveWorkoutDetails(id, { ...detailsOf(workout), ...changed.current }));
  };

  const exercises = workout.exercises.filter((item) => item.sets.length > 0);
  const sets = exercises.reduce((total, item) => total + item.sets.length, 0);
  const records = exercises.flatMap((item) =>
    item.sets.flatMap((set) => (set.record ? [{ item, set, record: set.record }] : [])),
  );
  const minutes =
    workout.started_at && workout.finished_at
      ? Math.round((Date.parse(workout.finished_at) - Date.parse(workout.started_at)) / 60000)
      : null;
  const stats = [
    ...(minutes !== null ? [{ value: minutes, label: t('done.minutes') }] : []),
    { value: exercises.length, label: t('done.exercises') },
    { value: sets, label: t('done.sets') },
  ];

  const allDone =
    workout.shortened &&
    workout.exercises.every(
      (item) =>
        item.sets.filter((s) => s.type !== 'warmup').length >=
        // Without weight there is no plan of sets: one is enough.
        (item.record_type === 'weighted' ? (item.plan?.sets ?? 1) : 1),
    );

  return (
    <section className="done">
      <div className="done-head">
        <span className="done-mark" aria-hidden="true">
          <Icon name="check" />
        </span>
        <div>
          <p className="hint">
            {/* Finished after midnight, it belongs to the day before. */}
            {t(workout.performed_on === today() ? 'done.title' : 'summary.title')}
          </p>
          <h1>{workout.day_name ?? t('workout.title')}</h1>
        </div>
      </div>
      <ul className="done-stats">
        {stats.map((stat) => (
          <li key={stat.label}>
            <strong>{stat.value}</strong>
            <span>{stat.label}</span>
          </li>
        ))}
      </ul>
      {workout.light_week && <p className="hint">{t('lightWeek.done')}</p>}
      {allDone && <p className="hint">{t('summary.short')}</p>}
      {records.length > 0 && (
        <div className="card done-records" data-coach="cups">
          <h2>{t('summary.records')}</h2>
          {records.map(({ item, set, record }) => (
            <p key={set.id} className="record-line">
              <RecordMark
                record={record}
                set={set}
                share={{ exercise: item.name, day: workout.performed_on }}
              />
              <span>
                {item.name}: {formatWeight(set.weight)} × {set.reps}
                {record.form_returned && <small> · {t('workout.formBack')}</small>}
              </span>
            </p>
          ))}
        </div>
      )}
      <ProgressChanges id={id} />
      <FeltEasier workout={workout} onSave={save} />
      {exercises.length > 0 && <h2 className="label">{t('summary.exercises')}</h2>}
      <DoneExercises items={exercises} light={workout.light_week} />
      <NextStep />
      <SkippedList workout={workout} />
      <WhySkipped workout={workout} onAnswered={replace} />
      <WorkoutNote workout={workout} onSave={save} />
      <ShareButton card={workoutCard(workout)} />
      <p className="hint">{t('done.rest')}</p>
    </section>
  );
}
