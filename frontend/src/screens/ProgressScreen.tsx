/** "Am I getting anywhere": one sentence, the exercises by status, the weeks. */
import { useCallback } from 'react';

import { getProgress, type ExerciseProgress, type ProgressOverview } from '../api/client';
import { LoadError, Skeleton } from '../components';
import { formatDate, formatSet, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';

const GROUPS = ['growing', 'holding', 'plateau', 'low_data'] as const;

function conclusion(exercises: ExerciseProgress[]): string {
  const total = exercises.filter((row) => row.status !== 'low_data').length;
  const count = exercises.filter((row) => row.status === 'growing').length;
  if (!total) return t('progress.empty');
  if (!count) return t('progress.none');
  return t(count * 2 >= total ? 'progress.yes' : 'progress.some', {
    count: `${count}`,
    total: `${total}`,
  });
}

function change({ before, after, status }: ExerciseProgress): string {
  const to = formatSet({ type: 'work', ...after });
  if (!before) return to;
  const from = formatSet({ type: 'work', ...before });
  if (from !== to) return `${from} → ${to}`;
  // The same best set and still growing: more repetitions in the whole workout.
  return status === 'growing' ? `${to}, ${t('progress.moreReps')}` : `${from} → ${to}`;
}

export function ProgressScreen(props: { version: number; onOpen: (id: number) => void }) {
  const { version, onOpen } = props;
  const load = useCallback(() => {
    void version;
    return getProgress(today());
  }, [version]);
  const { data, error, reload } = useLoad<ProgressOverview>(load);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;

  return (
    <>
      <h1>{t('progress.title')}</h1>
      <p>{conclusion(data.exercises)}</p>
      <p className="hint">{t('progress.period')}</p>
      {GROUPS.map((status) => {
        const rows = data.exercises.filter((row) => row.status === status);
        if (!rows.length) return null;
        return (
          <section key={status}>
            <h2>{t(`progress.${status}`)}</h2>
            <ul className="list stack">
              {rows.map((row) => (
                <li key={row.exercise_id}>
                  <button
                    type="button"
                    className="card today-row"
                    onClick={() => onOpen(row.exercise_id)}
                  >
                    <span>{row.name}</span>
                    <strong>{change(row)}</strong>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
      <section className="card">
        <h2>{t('progress.weeks')}</h2>
        <ul className="list">
          {data.weeks.map((week, index) => (
            <li key={week.start} className="week-row">
              <span>
                {index === data.weeks.length - 1
                  ? t('progress.thisWeek')
                  : t('progress.week', { date: formatDate(week.start) })}
              </span>
              <strong>{week.workouts}</strong>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
