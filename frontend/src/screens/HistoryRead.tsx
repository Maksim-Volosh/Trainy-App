import { useCallback } from 'react';

import { getHistory, getProfile, getProgress } from '../api/client';
import { formatDate, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { useCount, useStages } from './scene';
import { TrainerMark } from './Trainer';

const TIMES = [500, 1700, 2600, 3500] as const;

/** After an import: the trainer "reads" the history and says what it found. */
export function HistoryRead({ onDone }: { onDone: () => void }) {
  const load = useCallback(
    () => Promise.all([getHistory(), getProgress(today()), getProfile()]),
    [],
  );
  const { data } = useLoad(load);
  const stage = useStages(data !== undefined, TIMES);

  const [history, progress, profile] = data ?? [[], undefined, undefined];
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

  return (
    <>
      <div className="reading">
        <TrainerMark size={104} spin={stage < 4} />
        <h1>{t(stage < 4 ? 'reading.title' : 'reading.done')}</h1>
      </div>
      <ul className="done-stats">
        <li>
          <strong>{workouts}</strong>
          <span>{t('reading.workouts')}</span>
        </li>
        <li>
          <strong>{sets}</strong>
          <span>{t('reading.sets')}</span>
        </li>
        <li>
          <strong>{records}</strong>
          <span>{t('reading.records')}</span>
        </li>
      </ul>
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
