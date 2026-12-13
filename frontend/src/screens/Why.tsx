/** Why an exercise is growing, stuck or going down. */
import { useCallback } from 'react';

import { getExercise, getWhy, type Why } from '../api/client';
import { LoadError, Sheet, Skeleton } from '../components';
import { formatDate, formatNumber, formatStatus, formatWeight, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { PlateauOptions } from './Plateau';
import { priorText, Reasons } from './Stage';
import { SuggestionBlock } from './SuggestionBlock';
import { isScattered, TrendChart } from './Trend';

function verdict(why: Why): string {
  const { status, low_data, then, now, since, last_date, stage_start, workouts } = why;
  if (status === 'low_data') {
    if (!last_date) return t('why.empty');
    if (low_data === 'few' && why.settled > 0) return t('why.settling', { count: `${workouts}` });
    if (stage_start && low_data === 'few')
      return t('why.fewStage', { date: formatDate(stage_start), count: `${workouts}` });
    return t(`why.${low_data ?? 'few'}`, { date: formatDate(last_date) });
  }
  if (!then || !now) return '';
  const change = Math.round((now.level / then.level - 1) * 100);
  const values = {
    count: `${why.window}`,
    percent: `${change > 0 ? '+' : change < 0 ? '−' : ''}${formatNumber(Math.abs(change))}`,
    date: formatDate(since ?? then.day),
    then: formatWeight(then.level),
    now: formatWeight(now.level),
  };
  return `${t('why.compare', values)} ${t(`why.${status}`, values)}`;
}

/** The one advice: the same weight and repetitions as in the workout, and what to change. */
function Todo(props: Props & { change: Why['change'] }) {
  const { exerciseId, change } = props;
  const load = useCallback(() => getExercise(exerciseId, today()), [exerciseId]);
  const { data } = useLoad(load);
  if (!data?.suggestion) return null;
  return (
    <>
      <h3 className="label">{t('why.todo')}</h3>
      <SuggestionBlock suggestion={data.suggestion} history={data.history.slice(0, 3)} />
      {change && change !== 'regular' && <PlateauOptions {...props} change={change} />}
    </>
  );
}

/** What follows from the numbers, said like a coach: what to change and what to watch. */
function Conclusion({ why }: { why: Why }) {
  const parts = [
    why.change ? t(`change.${why.change}`) : null,
    why.trend.length > 0 && isScattered(why.trend, why.status) ? t('trend.scatter') : null,
  ].filter((part) => part !== null);
  return parts.length > 0 ? <p>{parts.join(' ')}</p> : null;
}

function Explanation({ why, ...props }: Props & { why: Why }) {
  const { status, stage_start, stage_paused_on } = why;
  return (
    <>
      <p>
        <span className={`status ${status}`}>{formatStatus(status, why.since)}</span>
      </p>
      <p>{verdict(why)}</p>
      <Conclusion why={why} />
      {/* Where the break is one of the reasons it is told there, with the same dates. */}
      {stage_start && stage_paused_on && !why.reasons.some((r) => r.code === 'break') && (
        <p className="hint">
          {t('why.break', { since: formatDate(stage_paused_on), date: formatDate(stage_start) })}
        </p>
      )}
      {why.trend.length > 0 && (
        <TrendChart points={why.trend} window={why.window} then={why.then} now={why.now} />
      )}
      {why.prior && (
        <p>
          {priorText(why.prior)} <small className="meta line">{formatDate(why.prior.day)}</small>
        </p>
      )}
      <Reasons reasons={why.reasons} />
      <Todo {...props} change={why.change} />
      {why.trend.length > 0 && (
        <details className="card">
          <summary>{t('why.how')}</summary>
          <p className="hint">{t('why.chartHint')}</p>
          {why.window > 0 && (
            <>
              <p className="hint">
                {t('why.groupsHint', {
                  count: `${why.window}`,
                  workouts: why.window < 5 ? 'тренировки' : 'тренировок',
                })}
              </p>
              <p className="hint">{t('why.medianHint')}</p>
            </>
          )}
          {why.window > 0 && why.grow_percent !== null && (
            <p className="hint">
              {why.slow_percent === null
                ? t('why.limitsFew', {
                    count: `${why.window}`,
                    grow: formatNumber(why.grow_percent),
                  })
                : t('why.limits', {
                    count: `${why.window}`,
                    grow: formatNumber(why.grow_percent),
                    slow: formatNumber(why.slow_percent),
                  })}
            </p>
          )}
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
          <Explanation {...props} why={data} />
        </>
      )}
    </Sheet>
  );
}
