/** Why an exercise is growing, stuck or going down. */
import { useCallback } from 'react';

import { getExercise, getWhy, type Why } from '../api/client';
import { LoadError, Sheet, Skeleton } from '../components';
import { formatDate, formatNumber, formatWeight, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { PlateauOptions } from './Plateau';
import { reasonText } from './Stage';
import { SuggestionBlock } from './SuggestionBlock';
import { isScattered, TrendChart } from './Trend';

/** What the repetitions add to a standstill or a dip, when they soften it. */
function repsLine(why: Why): string | null {
  const trend = why.reps_trend;
  if (!trend || why.status === 'growing' || why.status === 'slow') return null;
  const values = {
    weight: formatWeight(trend.weight),
    then: `${trend.then}`,
    now: `${trend.now}`,
  };
  if (trend.direction === 'up' && trend.now > trend.then) return t('why.repsUp', values);
  return why.status === 'decline' && trend.direction !== 'down' ? t('why.repsKept', values) : null;
}

function verdict(why: Why): string | string[] {
  const { status, low_data, then, now, since, last_date, stage_start, workouts } = why;
  if (status === 'low_data') {
    if (!last_date) return t('why.empty');
    if (low_data === 'few' && why.settled > 0) return t('why.settling', { count: `${workouts}` });
    if (stage_start && low_data === 'few')
      return t('why.fewStage', { date: formatDate(stage_start), count: `${workouts}` });
    return t(`why.${low_data ?? 'few'}`, {
      date: formatDate(last_date),
      count: `${workouts}`,
    });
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
  // The comparison and what follows from it, each in its own paragraph.
  // A softened status is said by the line about the repetitions, not by the words of a dip.
  if (why.shown_status !== status) return [t('why.compare', values)];
  return [t('why.compare', values), t(`why.${status}`, values)];
}

// What the advice and the scatter already say, so they are not told twice.
const SAID = new Set(['irregular', 'jumps', 'break']);
// So that the conclusion stays short, the reasons beyond these are left out.
const REASONS_SHOWN = 2;

/** What follows from the numbers, said like a coach: what to change, what stood in the way. */
function conclusionOf(why: Why): string[] {
  const { stage_start, stage_paused_on, prior } = why;
  // A pause and the reasons are about what stands in the way: for an exercise that grows
  // there is nothing to explain.
  const growing = why.status === 'growing';
  const kind = why.status === 'slow' ? 'slow' : why.status === 'low_data' ? 'few' : 'stuck';
  const pause =
    !growing && stage_start && stage_paused_on
      ? `${t('why.break', { since: formatDate(stage_paused_on), date: formatDate(stage_start) })} ${t(`why.breakNote.${kind}`)}`
      : null;
  const before = prior
    ? t(prior.regained ? 'why.priorRegained' : 'why.priorNot', {
        set: `${formatWeight(prior.weight)} × ${prior.reps}`,
      })
    : null;
  // The exercise had a pause of its own: the comparison starts after it.
  const back = why.exercise_back_on;
  const own =
    !growing && why.status !== 'low_data' && why.exercise_paused_on && back
      ? t('why.exerciseBreak', {
          since: formatDate(why.exercise_paused_on),
          date: formatDate(back),
          days: formatNumber(
            Math.round((Date.parse(back) - Date.parse(why.exercise_paused_on)) / 86_400_000),
          ),
          count: formatNumber(why.trend.filter((point) => point.date >= back).length),
        })
      : null;
  const others = growing
    ? []
    : why.reasons.filter((r) => !SAID.has(r.code)).slice(0, REASONS_SHOWN);
  // One thought per paragraph: a long block is hard to read on a phone.
  const parts = [
    why.change ? t(`change.${why.change}`) : null,
    pause ? [pause, before].filter((part) => part !== null).join(' ') : null,
    own,
    ...others.map(reasonText),
    why.trend.length > 0 && isScattered(why.trend, why.status) ? t('trend.scatter') : null,
  ].filter((part) => part !== null);
  return parts;
}

/** What to do: the conclusion, then the same weight and repetitions as in the workout. */
function Todo(props: Props & { why: Why }) {
  const { exerciseId, why } = props;
  const load = useCallback(() => getExercise(exerciseId, today()), [exerciseId]);
  const { data } = useLoad(load);
  const conclusion = conclusionOf(why);
  const suggestion = data?.suggestion;
  if (!conclusion.length && !suggestion) return null;
  const { change } = why;
  return (
    <>
      <h3 className="label">{t('why.todo')}</h3>
      {conclusion.map((part) => (
        <p key={part}>{part}</p>
      ))}
      {suggestion && <SuggestionBlock suggestion={suggestion} history={data.history} />}
      {suggestion && change && change !== 'regular' && (
        <PlateauOptions {...props} change={change} />
      )}
    </>
  );
}

function Explanation({ why, ...props }: Props & { why: Why }) {
  return (
    <>
      {[verdict(why), repsLine(why) ?? []].flat().map((part) => (
        <p key={part}>{part}</p>
      ))}
      {why.trend.length > 0 && (
        <TrendChart points={why.trend} window={why.window} then={why.then} now={why.now} />
      )}
      <Todo {...props} why={why} />
      {why.trend.length > 0 && (
        <details className="card" data-coach="chart">
          <summary>{t('why.how')}</summary>
          <p className="hint">{t('why.chartHint')}</p>
          {why.window > 0 && (
            <>
              <p className="hint">
                {t('why.groupsHint', {
                  count: `${why.window}`,
                  workouts: t(why.window < 5 ? 'why.workoutsFew' : 'why.workoutsMany'),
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
          <p className="hint">{t('reason.unseen')}</p>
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
