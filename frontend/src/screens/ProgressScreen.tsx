/** "Am I getting anywhere": one sentence and the exercises by status. */
import { useCallback, useState } from 'react';

import {
  getProgress,
  type ExerciseProgress,
  type ProgressOverview,
  type Scope,
} from '../api/client';
import { Cell, LoadError, Skeleton } from '../components';
import { formatSet, formatStatus, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { priorText, Reasons, ScopeSwitch } from './Stage';
import { WhySheet } from './Why';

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
    down: `${down}`,
    stuck: `${stuck}`,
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
  const [why, setWhy] = useState<number | null>(null);
  const [scope, setScope] = useState<Scope>('stage');
  const load = useCallback(() => {
    void version;
    return getProgress(today(), scope);
  }, [version, scope]);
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

  const wanted = query.trim().toLowerCase();
  const found = data.exercises.filter((row) => row.name.toLowerCase().includes(wanted));

  return (
    <>
      {data.stage_start && (
        <ScopeSwitch start={data.stage_start} scope={scope} onChange={setScope} />
      )}
      <p>{conclusion(data.exercises)}</p>
      <Reasons reasons={data.reasons} />
      <p className="hint">{t('progress.period')}</p>
      {data.exercises.length > 0 && (
        <input
          type="search"
          value={query}
          placeholder={t('progress.search')}
          aria-label={t('progress.search')}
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
                  {row.status === 'low_data' && scope === 'stage' && data.stage_start && (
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
                      {formatStatus(row.status, row.since)} · {t('why.open')} ›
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
        <WhySheet exerciseId={why} scope={scope} onClose={() => setWhy(null)} onChanged={reload} />
      )}
    </>
  );
}
