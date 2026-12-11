/** Why an exercise is growing, stuck or going down. */
import { useCallback } from 'react';

import { getWhy, type Why } from '../api/client';
import { LoadError, Sheet, Skeleton } from '../components';
import { formatDate, formatNumber, formatStatus, formatWeight, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { PlateauOptions } from './Plateau';
import { priorText, Reasons } from './Stage';
import { TrendChart } from './Trend';

function verdict(why: Why): string {
  const { status, low_data, then, now, since, last_date, stage_start, workouts } = why;
  if (status === 'low_data') {
    if (!last_date) return t('why.empty');
    if (stage_start && low_data === 'few')
      return t('why.fewStage', { date: formatDate(stage_start), count: `${workouts}` });
    return t(`why.${low_data ?? 'few'}`, { date: formatDate(last_date) });
  }
  if (!then || !now) return '';
  const percent = formatNumber(Math.abs(Math.round((now.level / then.level - 1) * 100)));
  const values = { percent, date: formatDate(since ?? then.day) };
  if (stage_start && (status === 'growing' || status === 'slow')) return t('why.upStage', values);
  if (stage_start && status === 'decline') return t('why.declineStage', values);
  return t(`why.${status}`, values);
}

function Next({ why }: { why: Why }) {
  const { goals, needed, now, status } = why;
  if (needed === null || !now) return null;
  return (
    <>
      <h3 className="label">{t('why.next')}</h3>
      {goals.map((goal) => (
        <p key={`${goal.weight}-${goal.reps}`}>
          <strong>
            {formatWeight(goal.weight)} × {goal.reps}
          </strong>{' '}
          {t(goal.workouts === 1 ? 'why.once' : 'why.twice', {
            status: t(`status.${goal.becomes}`),
          })}
        </p>
      ))}
      {goals.length === 0 && (
        <p>
          {t(status === 'decline' ? 'why.farDown' : 'why.far', {
            needed: formatWeight(needed),
            now: formatWeight(now.level),
          })}
        </p>
      )}
    </>
  );
}

function Explanation({ why }: { why: Why }) {
  const { status, stage_start, stage_paused_on } = why;
  return (
    <>
      <p>
        <span className={`status ${status}`}>{formatStatus(status, why.since)}</span>
      </p>
      <p>{verdict(why)}</p>
      {stage_start && stage_paused_on && (
        <p className="hint">
          {t('why.sinceBreak', {
            date: formatDate(stage_start),
            since: formatDate(stage_paused_on),
          })}
        </p>
      )}
      {why.trend && <TrendChart trend={why.trend} />}
      {why.prior && (
        <p>
          {priorText(why.prior)} <small className="meta line">{formatDate(why.prior.day)}</small>
        </p>
      )}
      <Reasons reasons={why.reasons} />
      <Next why={why} />
      {why.trend && (
        <details className="card">
          <summary>{t('why.how')}</summary>
          <p className="hint">{t('why.levelHint')}</p>
        </details>
      )}
    </>
  );
}

interface Props {
  exerciseId: number;
  onClose: () => void;
  onChanged?: () => void;
  /** Replacing for one workout only; absent where there is no workout to start. */
  onToday?: () => void;
}

export function WhySheet(props: Props) {
  const { exerciseId } = props;
  const load = useCallback(() => getWhy(exerciseId, today()), [exerciseId]);
  const { data, error, reload } = useLoad(load);

  return (
    <Sheet title={t('why.title')} onClose={props.onClose}>
      {error !== undefined ? (
        <LoadError onRetry={reload} />
      ) : !data ? (
        <Skeleton />
      ) : (
        <>
          <Explanation why={data} />
          {data.actions && <PlateauOptions {...props} />}
        </>
      )}
    </Sheet>
  );
}
