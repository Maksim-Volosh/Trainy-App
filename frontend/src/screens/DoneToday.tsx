import { useCallback } from 'react';

import { getWorkout } from '../api/client';
import { Skeleton } from '../components';
import { RecordMark } from '../RecordMark';
import { formatTimedSet, formatWeight } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { SkippedList, WhySkipped } from './Skipped';
import { typeMark } from './SetRow';
import { Icon } from '../icons';
import { ShareButton } from '../ShareButton';
import { workoutCard } from '../share';

/** What the home screen shows once today's workout is finished: how it went. */
export function DoneToday({ id }: { id: number }) {
  const load = useCallback(() => getWorkout(id), [id]);
  const { data: workout, reload } = useLoad(load);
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
      <div className="done-list">
        {exercises.map((item) => (
          <section key={item.id}>
            <h3>{item.name}</h3>
            <ul className="done-sets">
              {item.sets.map((set, index) => {
                // A set to failure is named so; a warm-up is not asked about the reserve.
                const failure = set.type === 'failure';
                const left = failure ? null : set.reps_in_reserve;
                return (
                  <li key={set.id}>
                    <span className="set-type done">{typeMark(set.type, index + 1)}</span>
                    <span>
                      {item.record_type === 'weighted'
                        ? `${formatWeight(set.weight)} × ${set.reps}`
                        : formatTimedSet(set, item.record_type)}
                      {failure && <small>{t('set.failure')}</small>}
                      {left !== null && (
                        <small>
                          {t('workout.reserve')} {left === 4 ? '4+' : left}
                        </small>
                      )}
                    </span>
                    {set.record && <RecordMark record={set.record} set={set} />}
                  </li>
                );
              })}
            </ul>
          </section>
        ))}
      </div>
      <SkippedList workout={workout} />
      <ShareButton card={workoutCard(workout)} />
      <WhySkipped id={id} workout={workout} onAnswered={reload} />
      <p className="hint">{t('done.rest')}</p>
    </section>
  );
}
