import { useCallback } from 'react';

import { getHistory, getHistoryInsights, getProfile, getProgress } from '../api/client';
import { formatDate, formatNumber, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { useCount, useStages } from './scene';

const TIMES = [500, 1700, 2600, 3500] as const;

/** A long figure gets a smaller type so that it stays in its tile. */
const digits = (value: number) => (`${value}`.length >= 5 ? 'long' : '');

/** After an import: the trainer "reads" the history and says what it found. */
export function HistoryRead({
  days,
  onDays,
  onDone,
}: {
  /** How many times a week the user said they train, if they did. */
  days: number | null;
  onDays: (days: number) => void;
  onDone: () => void;
}) {
  const load = useCallback(
    () => Promise.all([getHistory(), getProgress(today()), getProfile(), getHistoryInsights()]),
    [],
  );
  const { data } = useLoad(load);
  const stage = useStages(data !== undefined, TIMES);

  const [history, progress, profile, insights] = data ?? [[], undefined, undefined, null];
  const byHistory = insights ? Math.min(7, Math.max(1, Math.round(insights.per_week))) : null;
  const chosen = days ?? byHistory;
  const workouts = useCount(history.length, stage >= 1);
  const sets = useCount(
    history.reduce((sum, item) => sum + item.sets, 0),
    stage >= 1,
  );
  const records = useCount(
    history.reduce((sum, item) => sum + item.gold + item.blue, 0),
    stage >= 1,
  );
  const stuck = (progress?.exercises ?? []).filter((row) =>
    ['holding', 'plateau', 'decline'].includes(row.status),
  ).length;

  const show = (shown: boolean) => (shown ? 'found on' : 'found');
  const percent = (share: number) => `${Math.round(share * 100)}%`;

  return (
    <>
      <div className="reading">
        <h1>{t(stage < 4 ? 'reading.title' : 'reading.done')}</h1>
      </div>
      <ul className="done-stats three">
        <li>
          <strong className={digits(workouts)}>{workouts}</strong>
          <span>{t('reading.workouts')}</span>
        </li>
        <li>
          <strong className={digits(sets)}>{sets}</strong>
          <span>{t('reading.sets')}</span>
        </li>
        <li>
          <strong className={digits(records)}>{records}</strong>
          <span>{t('reading.records')}</span>
        </li>
      </ul>
      {insights && (
        <section className={`card ${show(stage >= 2)}`}>
          <p className="hint">
            {t('reading.period', {
              first: formatDate(insights.first_day),
              last: formatDate(insights.last_day),
            })}
          </p>
          <h2>{t('reading.often')}</h2>
          <p>{t('reading.byHistory', { count: formatNumber(insights.per_week) })}</p>
          <div className="chips" role="group" aria-label={t('reading.often')}>
            {[1, 2, 3, 4, 5, 6, 7].map((count) => (
              <button
                key={count}
                type="button"
                className="chip"
                aria-pressed={chosen === count}
                onClick={() => onDays(count)}
              >
                {count}
              </button>
            ))}
          </div>
          {days !== null && byHistory !== null && days !== byHistory && (
            <p className="hint">
              {t('reading.differs', { said: `${days}`, history: `${byHistory}` })}
            </p>
          )}
        </section>
      )}
      {insights && insights.most.length > 0 && (
        <section className={`card ${show(stage >= 3)}`}>
          <h2>{t('reading.most')}</h2>
          <p>
            {insights.most
              .map((row) => `${t(`muscle.${row.muscle}`)} ${percent(row.share)}`)
              .join(' · ')}
          </p>
          {insights.forgotten.length > 0 && (
            <>
              <h2>{t('reading.forgotten')}</h2>
              <p>{insights.forgotten.map((row) => t(`muscle.${row.muscle}`)).join(' · ')}</p>
            </>
          )}
        </section>
      )}
      {progress?.stage_start && (
        <p className={show(stage >= 2)}>
          {t('reading.break', { date: formatDate(progress.stage_start) })}
        </p>
      )}
      <p className={show(stage >= 3)}>
        {stuck > 0 ? (
          <>
            <span className="status plateau">{t('reading.stuck', { count: `${stuck}` })}</span>{' '}
            {t('reading.stuckText')}
          </>
        ) : (
          t('reading.allGood')
        )}
      </p>
      <p className={show(stage >= 4)}>
        {t('onboarding.readyHistory', { count: `${profile?.exercises_with_history ?? 0}` })}
      </p>
      <button type="button" onClick={onDone}>
        {t('onboarding.next')}
      </button>
    </>
  );
}
