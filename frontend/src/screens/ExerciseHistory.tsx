/** Every workout with one exercise, newest first; a tap opens that workout to correct it. */
import { useCallback, useState } from 'react';

import { getExercise } from '../api/client';
import { LoadError, Skeleton } from '../components';
import { today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { HistoryEntry } from './ExerciseCard';
import { ExerciseGraph } from './ExerciseGraph';
import { ValueGraph } from './ValueGraph';

interface Props {
  id: number;
  version: number;
  onOpen: (workoutId: number) => void;
}

export function ExerciseHistory({ id, version, onOpen }: Props) {
  const load = useCallback(() => {
    void version;
    return getExercise(id, today());
  }, [id, version]);
  const { data, error, reload } = useLoad(load);
  const [tab, setTab] = useState<'history' | 'graph'>('history');
  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;

  return (
    <>
      <h1>{data.name}</h1>
      <div className="seg two" role="group" aria-label={data.name}>
        <i
          aria-hidden="true"
          style={{ transform: `translateX(${tab === 'history' ? 0 : 100}%)` }}
        />
        {(['history', 'graph'] as const).map((name) => (
          <button key={name} type="button" aria-pressed={tab === name} onClick={() => setTab(name)}>
            {t(name === 'history' ? 'exerciseHistory.tabHistory' : 'exerciseHistory.tabGraph')}
          </button>
        ))}
      </div>
      {tab === 'graph' &&
        (data.record_type === 'weighted' ? (
          <ExerciseGraph id={id} version={version} onOpen={onOpen} />
        ) : (
          <ValueGraph exercise={data} />
        ))}
      {tab === 'history' && <p className="hint">{t('exerciseHistory.hint')}</p>}
      {tab === 'history' && data.history.length === 0 && (
        <p className="hint">{t('exerciseHistory.empty')}</p>
      )}
      {tab === 'history' && (
        <ul className="list stack">
          {data.history.map((entry) => (
            <li key={`${entry.workout_id}-${entry.performed_on}`}>
              <button
                type="button"
                className="card"
                disabled={entry.workout_id === null}
                onClick={() => entry.workout_id !== null && onOpen(entry.workout_id)}
              >
                <HistoryEntry entry={entry} kind={data.record_type} />
              </button>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
