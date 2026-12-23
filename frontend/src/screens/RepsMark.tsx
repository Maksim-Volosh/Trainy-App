/** A small win while the best set stands still: more repetitions over several workouts. */

import { useState } from 'react';

import type { ExerciseProgress } from '../api/client';
import { formatDate, formatWeight } from '../format';
import { countForm, t } from '../i18n';
import { Icon } from '../icons';

type Trend = NonNullable<ExerciseProgress['reps_trend']>;

/** Growth by the best set says enough by itself: the mark is for everything else. */
export function worthMarking(row: ExerciseProgress): Trend | null {
  const trend = row.reps_trend;
  const growing = row.shown_status === 'growing' || row.shown_status === 'slow';
  return trend && !growing && trend.direction === 'up' && trend.now > trend.then ? trend : null;
}

export function gainText(trend: Trend): string {
  const gain = trend.now - trend.then;
  const values = {
    gain: `${gain}`,
    reps: t(`reps.${countForm(gain)}`),
    weight: formatWeight(trend.weight),
  };
  return trend.weeks
    ? t('progress.repsWeeks', {
        ...values,
        n: `${trend.weeks}`,
        weeks: t(`weeks.${countForm(trend.weeks)}`),
      })
    : t('progress.repsDays', values);
}

/** The chip and, under it once tapped, the workouts it was seen in. */
export function RepsMark({ trend }: { trend: Trend }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button"
        className="status reps-up"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        <Icon name="up" />
        {t('status.repsUp')}
      </button>
      {open && (
        <div className="reps-detail">
          <p>{gainText(trend)}</p>
          <ul>
            {trend.workouts.map((workout) => (
              <li key={workout.day}>
                <span>{formatDate(workout.day)}</span>
                <span>{workout.reps.join(', ')}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </>
  );
}
