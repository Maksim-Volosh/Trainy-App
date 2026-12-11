/** Why an exercise is growing, holding or stuck, with the workouts that say so. */
import { useCallback } from 'react';

import { getWhy, type Why } from '../api/client';
import { LoadError, Sheet, Skeleton } from '../components';
import { formatDate, formatSet, formatWeight, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { PlateauOptions } from './Plateau';

type Side = NonNullable<Why['before']>;

const reps = (side: Side) => side.reps.join(', ');
const set = (side: Side) => `${formatWeight(side.weight)} × ${reps(side)}`;

const DAY = 24 * 60 * 60 * 1000;

function verdict(why: Why): string[] {
  const { before, after, compared, workouts } = why;
  if (why.break_since) return [t('why.away', { date: formatDate(why.break_since) })];
  const restarted = why.restarted ? [t('why.restarted')] : [];
  if (!workouts) return [t('why.empty')];
  const from = compared[0].date;
  const to = compared[compared.length - 1].date;
  if (!before || !after) return [t('why.one', { date: formatDate(to) }), ...restarted];
  const dates = { count: `${workouts}`, from: formatDate(from), to: formatDate(to) };
  const lines = [t(workouts === 2 ? 'why.pair' : 'why.compare', dates)];
  const maximum = {
    before: why.estimate_before === null ? '' : formatWeight(why.estimate_before),
    after: why.estimate_after === null ? '' : formatWeight(why.estimate_after),
  };
  if (why.status === 'growing') {
    if (why.grown_by === 'reps') {
      lines.push(
        t('why.reps', {
          weight: formatWeight(after.weight),
          before: reps(before),
          after: reps(after),
        }),
      );
    } else if (why.grown_by === 'estimate') {
      lines.push(t('why.estimate', maximum));
    } else {
      const weights = { before: formatWeight(before.weight), after: formatWeight(after.weight) };
      lines.push(t(why.grown_by === 'heavy' ? 'why.heavy' : 'why.weight', weights));
    }
    return [...lines, ...restarted];
  }
  lines.push(t('why.none'));
  const { estimate_before: was, estimate_after: now } = why;
  if (was !== null && now !== null) {
    lines.push(t('why.numbers', { ...maximum, percent: `${why.plateau_growth_percent}` }));
    if (now >= was * (1 + why.plateau_growth_percent / 100)) lines.push(t('why.lighter'));
  }
  if (why.status === 'holding') {
    const span = Math.round((Date.parse(to) - Date.parse(from)) / DAY);
    lines.push(
      workouts >= why.plateau_workouts && span >= why.plateau_days
        ? t('why.hidden')
        : t('why.notYet', {
            workouts: `${why.plateau_workouts}`,
            days: `${why.plateau_days}`,
            count: `${workouts}`,
            span: `${span}`,
          }),
    );
  }
  return [...lines, ...restarted];
}

function legend(compared: Why['compared']): string {
  const roles = new Set(compared.flatMap((w) => w.sets.map((s) => s.role)));
  const lows = [
    ...new Set(
      compared.flatMap((w) => (w.sets.some((s) => s.role === 'short') ? [w.reps_low] : [])),
    ),
  ];
  const reasons = [
    roles.has('warmup') && t('why.warmup'),
    roles.has('light') && t('why.light'),
    roles.has('short') && t('why.short', { reps: lows.sort((a, b) => a - b).join(' или ') }),
  ].filter(Boolean);
  return reasons.length ? t('why.legendMuted', { reasons: reasons.join('; ') }) : '';
}

function Explanation({ why }: { why: Why }) {
  const { before, after } = why;
  const muted = legend(why.compared);
  return (
    <>
      <p>
        <span className={`status ${why.status}`}>{t(`status.${why.status}`)}</span>
      </p>
      {verdict(why).map((line) => (
        <p key={line}>{line}</p>
      ))}
      {before && after && (
        <div className="card">
          <p>
            {t('why.before')}: <strong>{set(before)}</strong>
            <small> · {formatDate(before.date)}</small>
          </p>
          <p>
            {t(why.workouts === 2 ? 'why.last' : 'why.after')}: <strong>{set(after)}</strong>
            <small> · {formatDate(after.date)}</small>
          </p>
        </div>
      )}
      {why.already && <p>{t(why.status === 'growing' ? 'why.already' : 'why.coming')}</p>}
      {why.goals.length > 0 && (
        <>
          <h3 className="label">{t('why.next')}</h3>
          <p className="why-goals">
            {why.goals.map((goal, index) => (
              <span key={`${goal.weight}-${goal.reps}`}>
                {index > 0 && <small>{t('why.or')} </small>}
                <strong>
                  {formatWeight(goal.weight)} × {goal.reps}
                </strong>
              </span>
            ))}
          </p>
          <p className="hint">{t('why.nextHint')}</p>
        </>
      )}
      {why.compared.length > 0 && (
        <>
          <h3 className="label">{t('why.compared')}</h3>
          {[...why.compared].reverse().map((workout, index) => (
            <div key={`${workout.date}-${index}`} className="why-workout">
              <p>
                <small>{formatDate(workout.date)}</small>
                {workout.latest && <span className="status action">{t('why.latest')}</span>}
              </p>
              <p className="why-sets">
                {workout.sets.map((done, at) => (
                  <span key={at} className={done.role}>
                    {formatSet(done)}
                  </span>
                ))}
              </p>
            </div>
          ))}
          <p className="hint">
            {before && `${t('why.legendDeciding')} `}
            {muted}
          </p>
        </>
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
          {data.status === 'plateau' && <PlateauOptions {...props} />}
        </>
      )}
    </Sheet>
  );
}
