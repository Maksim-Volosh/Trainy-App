/** "Am I getting anywhere": one sentence and the exercises by status. */
import { useCallback, useState } from 'react';

import { getProgress, type ExerciseProgress, type ProgressOverview } from '../api/client';
import { Cell, LoadError, Skeleton } from '../components';
import { formatSet, formatStatus, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { priorText, Reasons } from './Stage';
import { WhySheet } from './Why';
import { Icon } from '../icons';

// The bad news first.
const GROUPS = ['decline', 'stuck', 'slow', 'growing', 'low_data'] as const;

function groupOf(status: ExerciseProgress['status']): (typeof GROUPS)[number] {
  return status === 'holding' || status === 'plateau' ? 'stuck' : status;
}

function conclusion(exercises: ExerciseProgress[]): string {
  const groups = exercises.map((row) => groupOf(row.status));
  const total = groups.filter((group) => group !== 'low_data').length;
  if (!total) return t('progress.empty');
  const down = groups.filter((group) => group === 'decline').length;
  const stuck = groups.filter((group) => group === 'stuck').length;
  if (!down && !stuck) return t('progress.allGrow', { total: `${total}` });
  return t('progress.notGrowing', {
    count: `${down + stuck}`,
    total: `${total}`,
  });
}

function change({ before, after }: ExerciseProgress): string {
  const set = (result: ExerciseProgress['after']) => formatSet({ type: 'work', ...result });
  return before ? `${set(before)} → ${set(after)}` : set(after);
}

interface Props {
  version: number;
  onOpen: (id: number) => void;
  /** All exercises and making an own one. */
  onLibrary: () => void;
}

export function ProgressScreen({ version, onOpen, onLibrary }: Props) {
  const [query, setQuery] = useState('');
  const [searching, setSearching] = useState(false);
  const [why, setWhy] = useState<number | null>(null);
  const load = useCallback(() => {
    void version;
    return getProgress(today());
  }, [version]);
  const { data, error, reload } = useLoad<ProgressOverview>(load);

  const library = (
    <ul className="group">
      <li>
        <Cell title={t('progress.all')} onClick={onLibrary} />
      </li>
    </ul>
  );
  if (error !== undefined) {
    return (
      <>
        <LoadError onRetry={reload} />
        {library}
      </>
    );
  }
  if (!data) return <Skeleton />;

  const wanted = searching ? query.trim().toLowerCase() : '';
  const found = data.exercises.filter((row) => row.name.toLowerCase().includes(wanted));

  return (
    <>
      <div className="progress-head">
        <p>{conclusion(data.exercises)}</p>
        {data.exercises.length > 0 && (
          <button
            type="button"
            className="icon"
            aria-label={t('progress.searchOpen')}
            aria-expanded={searching}
            onClick={() => {
              if (searching) setQuery('');
              setSearching(!searching);
            }}
          >
            <Icon name={searching ? 'close' : 'search'} />
          </button>
        )}
      </div>
      <Reasons reasons={data.reasons} />
      {searching && (
        <input
          type="search"
          className="search"
          value={query}
          placeholder={t('progress.searchHint')}
          aria-label={t('progress.search')}
          autoComplete="off"
          spellCheck={false}
          autoFocus
          onChange={(event) => setQuery(event.target.value)}
        />
      )}
      {wanted && !found.length && <p className="hint">{t('progress.notFound')}</p>}
      {GROUPS.map((group) => {
        const rows = found.filter((row) => groupOf(row.status) === group);
        if (!rows.length) return null;
        return (
          <section key={group}>
            <h2 className="label">{t(`progress.${group}`)}</h2>
            <ul className="group">
              {rows.map((row) => (
                <li key={row.exercise_id}>
                  <Cell
                    title={row.name}
                    value={change(row)}
                    onClick={() => onOpen(row.exercise_id)}
                  />
                  {row.status === 'low_data' && data.stage_start && (
                    <p className="hint">{t('progress.times', { count: `${row.workouts}` })}</p>
                  )}
                  {row.prior && <p className="hint">{priorText(row.prior)}</p>}
                  <div className="marks">
                    <button
                      type="button"
                      className={`status ${row.status}`}
                      aria-haspopup="dialog"
                      onClick={() => setWhy(row.exercise_id)}
                    >
                      {formatStatus(row.status, row.since)} · {t('why.open')}
                      <Icon name="chevronRight" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
      {library}
      {why !== null && (
        <WhySheet exerciseId={why} onClose={() => setWhy(null)} onChanged={reload} />
      )}
    </>
  );
}
