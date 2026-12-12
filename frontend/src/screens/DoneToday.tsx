import { useCallback } from 'react';

import { getWorkout } from '../api/client';
import { Cup, Skeleton } from '../components';
import { formatSet, formatWeight } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';

/** What the home screen shows once today's workout is finished: how it went. */
export function DoneToday({ id }: { id: number }) {
  const load = useCallback(() => getWorkout(id), [id]);
  const { data: workout } = useLoad(load);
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
          ✓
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
              <Cup color={record.color} />
              <span>
                {item.name}: {formatWeight(set.weight)} × {set.reps}
              </span>
            </p>
          ))}
        </div>
      )}
      <ul className="done-list">
        {exercises.map((item) => (
          <li key={item.id}>
            <strong>{item.name}</strong>
            <span className="hint">{item.sets.map(formatSet).join(', ')}</span>
          </li>
        ))}
      </ul>
      <p className="hint">{t('done.rest')}</p>
    </section>
  );
}
