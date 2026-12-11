/** Why an exercise is growing, stuck or going down, with the workouts that say so. */
import { useCallback, useState } from 'react';

import { getWhy, type Scope, type Why } from '../api/client';
import { LoadError, Sheet, Skeleton } from '../components';
import { formatDate, formatNumber, formatSet, formatStatus, formatWeight, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { PlateauOptions } from './Plateau';
import { priorText, Reasons, ScopeSwitch } from './Stage';

type Level = NonNullable<Why['now']>;

function verdict(why: Why, scope: Scope): string {
  const { status, low_data, then, now, since, last_date, stage_start, workouts } = why;
  if (status === 'low_data') {
    if (!last_date) return t('why.empty');
    if (scope === 'stage' && stage_start && low_data === 'few')
      return t('why.fewStage', { date: formatDate(stage_start), count: `${workouts}` });
    return t(`why.${low_data ?? 'few'}`, { date: formatDate(last_date) });
  }
  if (!then || !now) return '';
  const percent = formatNumber(Math.abs(Math.round((now.level / then.level - 1) * 100)));
  const values = { percent, date: formatDate(since ?? then.day) };
  if (scope === 'stage' && stage_start && (status === 'growing' || status === 'slow'))
    return t('why.upStage', values);
  if (scope === 'stage' && stage_start && status === 'decline')
    return t('why.declineStage', values);
  return t(`why.${status}`, values);
}

function level(point: Level): string {
  return t('why.level', { level: formatWeight(point.level) });
}

function Side({ title, point }: { title: string; point: Level }) {
  return (
    <p>
      {title} · {formatDate(point.day)}: <strong>{level(point)}</strong>{' '}
      <small className="meta line">
        {formatSet({ type: 'work', ...point })}, {formatDate(point.set_date)}
      </small>
    </p>
  );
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

function Explanation({ why, scope }: { why: Why; scope: Scope }) {
  const { then, now, status } = why;
  return (
    <>
      <p>
        <span className={`status ${status}`}>{formatStatus(status, why.since)}</span>
      </p>
      <p>{verdict(why, scope)}</p>
      {why.prior && (
        <p>
          {priorText(why.prior)} <small className="meta line">{formatDate(why.prior.day)}</small>
        </p>
      )}
      {then && now && (
        <div className="card">
          {why.peak && status !== 'decline' && <Side title={t('why.peak')} point={why.peak} />}
          <Side title={t(status === 'decline' ? 'why.peak' : 'why.then')} point={then} />
          <Side title={t('why.now')} point={now} />
        </div>
      )}
      <Reasons reasons={why.reasons} />
      <Next why={why} />
      {why.compared.length > 0 && (
        <>
          <h3 className="label">{t('why.compared')}</h3>
          {[...why.compared].reverse().map((workout) => (
            <div key={workout.date} className="why-workout">
              <p>
                <small>{formatDate(workout.date)}</small>
                {workout.latest && <span className="why-new">{t('why.latest')}</span>}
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
          <details className="card">
            <summary>{t('why.how')}</summary>
            <p className="hint">{t('why.levelHint')}</p>
            <p className="hint">{t('why.legend')}</p>
            {why.goals.length > 0 && <p className="hint">{t('why.nextHint')}</p>}
          </details>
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
  scope?: Scope;
}

export function WhySheet(props: Props) {
  const { exerciseId } = props;
  const [scope, setScope] = useState<Scope>(props.scope ?? 'stage');
  const load = useCallback(() => getWhy(exerciseId, today(), scope), [exerciseId, scope]);
  const { data, error, reload } = useLoad(load);

  return (
    <Sheet title={t('why.title')} onClose={props.onClose}>
      {error !== undefined ? (
        <LoadError onRetry={reload} />
      ) : !data ? (
        <Skeleton />
      ) : (
        <>
          {data.stage_start && (
            <ScopeSwitch start={data.stage_start} scope={scope} onChange={setScope} />
          )}
          <Explanation why={data} scope={scope} />
          {data.actions && <PlateauOptions {...props} />}
        </>
      )}
    </Sheet>
  );
}
