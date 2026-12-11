/** "Am I getting anywhere": one sentence and the exercises by status. */
import { useCallback, useState } from 'react';

import { getProgress, type ExerciseProgress, type ProgressOverview } from '../api/client';
import { Cell, LoadError, Skeleton } from '../components';
import { formatSet, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { PlateauSheet } from './Plateau';

const GROUPS = ['growing', 'holding', 'plateau', 'low_data'] as const;

function conclusion(exercises: ExerciseProgress[]): string {
  const total = exercises.filter((row) => row.status !== 'low_data').length;
  const count = exercises.filter((row) => row.status === 'growing').length;
  if (!total) return t('progress.empty');
  if (!count) return t('progress.none');
  return t(count * 2 >= total ? 'progress.yes' : 'progress.some', {
    count: `${count}`,
    total: `${total}`,
  });
}

/** A set, with the further ones when growth shows only in them. */
function sets(result: ExerciseProgress['after']): string {
  return [formatSet({ type: 'work', ...result }), ...result.more_reps].join(', ');
}

function change({ before, after, status }: ExerciseProgress): string {
  const to = sets(after);
  if (!before) return to;
  const from = sets(before);
  if (from !== to) return `${from} → ${to}`;
  // The same best set and still growing: more repetitions in the whole workout.
  return status === 'growing' ? `${to}, ${t('progress.moreReps')}` : `${from} → ${to}`;
}

interface Props {
  version: number;
  onOpen: (id: number) => void;
  /** All exercises and making an own one. */
  onLibrary: () => void;
}

export function ProgressScreen({ version, onOpen, onLibrary }: Props) {
  const [query, setQuery] = useState('');
  const [stuck, setStuck] = useState<number | null>(null);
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

  const wanted = query.trim().toLowerCase();
  const found = data.exercises.filter((row) => row.name.toLowerCase().includes(wanted));

  return (
    <>
      <p>{conclusion(data.exercises)}</p>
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
      {GROUPS.map((status) => {
        const rows = found.filter((row) => row.status === status);
        if (!rows.length) return null;
        return (
          <section key={status}>
            <h2 className="label">{t(`progress.${status}`)}</h2>
            <ul className="group">
              {rows.map((row) => (
                <li key={row.exercise_id}>
                  <Cell
                    title={row.name}
                    value={change(row)}
                    onClick={() => onOpen(row.exercise_id)}
                  />
                  {status === 'plateau' && (
                    <div className="marks">
                      <button
                        type="button"
                        className="status plateau"
                        aria-haspopup="dialog"
                        onClick={() => setStuck(row.exercise_id)}
                      >
                        {t('plateau.try')} ›
                      </button>
                    </div>
                  )}
                </li>
              ))}
            </ul>
          </section>
        );
      })}
      {library}
      {stuck !== null && (
        <PlateauSheet exerciseId={stuck} onClose={() => setStuck(null)} onChanged={reload} />
      )}
    </>
  );
}
