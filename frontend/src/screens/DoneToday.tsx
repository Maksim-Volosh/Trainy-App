import { useCallback, useEffect, useState } from 'react';

import { getStartPath, getWorkout, type StartPath } from '../api/client';
import { Skeleton } from '../components';
import { RecordMark } from '../RecordMark';
import { formatWeight, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { DoneExercises } from './DoneExercises';
import { SkippedList, WhySkipped } from './Skipped';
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

/** What the home screen shows once today's workout is finished: how it went. */
export function DoneToday({ id, version = 0 }: { id: number; version?: number }) {
  const load = useCallback(() => {
    // Under the summary this screen is open already: what was answered there is read again.
    void version;
    return getWorkout(id);
  }, [id, version]);
  const { data: workout, replace } = useLoad(load);
  if (!workout) return <Skeleton />;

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

  return (
    <section className="done">
      <div className="done-head">
        <span className="done-mark" aria-hidden="true">
          <Icon name="check" />
        </span>
        <div>
          <p className="hint">{t('done.title')}</p>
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
      {records.length > 0 && (
        <div className="card done-records">
          <h2>{t('summary.records')}</h2>
          {records.map(({ item, set, record }) => (
            <p key={set.id} className="record-line">
              <RecordMark record={record} set={set} />
              <span>
                {item.name}: {formatWeight(set.weight)} × {set.reps}
              </span>
            </p>
          ))}
        </div>
      )}
      <DoneExercises items={exercises} />
      <NextStep />
      <SkippedList workout={workout} />
      <ShareButton card={workoutCard(workout)} />
      <WhySkipped workout={workout} onAnswered={replace} />
      <p className="hint">{t('done.rest')}</p>
    </section>
  );
}
