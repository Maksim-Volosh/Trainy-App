/** "Am I getting anywhere": one sentence and the exercises by status. */
import { useCallback, useState } from 'react';

import { getProgress, type ExerciseProgress, type ProgressOverview } from '../api/client';
import { Cell, LoadError, Skeleton } from '../components';
import { formatStatus, today, weightText } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { priorText, Reasons } from './Stage';
import { RepsMark, worthMarking } from './RepsMark';
import { WhySheet } from './Why';
import { Icon } from '../icons';

// The bad news first.
const GROUPS = ['decline', 'stuck', 'growing', 'low_data'] as const;

function groupOf(status: ExerciseProgress['status']): (typeof GROUPS)[number] {
  if (status === 'holding' || status === 'plateau') return 'stuck';
  return status === 'slow' ? 'growing' : status;
}

/** Workouts with an exercise before it gets a status: three and three to compare. */
const REVIEW = 6;
const result = (r: { weight: number; reps: number }) => `${weightText(r.weight)}×${r.reps}`;

function FirstReview({ row }: { row: ExerciseProgress }) {
  const done = Math.min(row.sessions, REVIEW);
  const start = row.first;
  const moved = start && row.sessions > 1 && result(start) !== result(row.after);
  return (
    <div className="first-review">
      <p className="first-count">
        <span>{t('progress.firstCount', { done: `${done}`, total: `${REVIEW}` })}</span>
        <span className="dots-row" aria-hidden="true">
          {Array.from({ length: REVIEW }, (_, i) => (
            <i key={i} className={i < done ? 'on' : ''} />
          ))}
        </span>
      </p>
      {start && (
        <p className="hint">
          {moved
            ? t('progress.firstMoved', { start: result(start), now: result(row.after) })
            : t('progress.firstStart', { start: result(start) })}
        </p>
      )}
    </div>
  );
}

/** Nobody has trained yet: what the first workouts will open, instead of an empty page. */
function Ladder() {
  const rungs = ['scene.unlock.first', 'scene.unlock.second', 'scene.unlock.sixth'] as const;
  return (
    <section>
      <h2 className="label">{t('progress.first')}</h2>
      <ol className="ladder">
        {rungs.map((key, index) => (
          <li key={key}>
            <span className="ladder-n">{index === 2 ? REVIEW : index + 1}</span>
            {t(key)}
          </li>
        ))}
      </ol>
    </section>
  );
}

function conclusion(exercises: ExerciseProgress[]): string {
  const groups = exercises.map((row) => groupOf(row.shown_status));
  const total = groups.filter((group) => group !== 'low_data').length;
  if (!total) return '';
  const down = groups.filter((group) => group === 'decline').length;
  const stuck = groups.filter((group) => group === 'stuck').length;
  if (!down && !stuck) return t('progress.allGrow', { total: `${total}` });
  return t('progress.notGrowing', {
    count: `${down + stuck}`,
    total: `${total}`,
  });
}

interface Props {
  version: number;
  onOpen: (id: number) => void;
}

export function ProgressScreen({ version, onOpen }: Props) {
  const [query, setQuery] = useState('');
  const [searching, setSearching] = useState(false);
  const [why, setWhy] = useState<number | null>(null);
  const load = useCallback(() => {
    void version;
    return getProgress(today());
  }, [version]);
  const { data, error, reload } = useLoad<ProgressOverview>(load);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;

  const wanted = searching ? query.trim().toLowerCase() : '';
  const found = data.exercises.filter((row) => row.name.toLowerCase().includes(wanted));

  return (
    <>
      <div className="progress-head" data-coach="progress">
        {conclusion(data.exercises) && <p>{conclusion(data.exercises)}</p>}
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
      {data.exercises.length === 0 && <Ladder />}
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
        const rows = found.filter((row) => groupOf(row.shown_status) === group);
        if (!rows.length) return null;
        return (
          <section key={group}>
            <h2 className="label">
              {t(group === 'low_data' ? 'progress.first' : `progress.${group}`)}
            </h2>
            <ul className="group">
              {rows.map((row) => (
                <li key={row.exercise_id}>
                  <Cell title={row.name} onClick={() => onOpen(row.exercise_id)} />
                  {row.status === 'low_data' && <FirstReview row={row} />}
                  {row.prior && <p className="hint">{priorText(row.prior)}</p>}
                  <div className="marks">
                    <button
                      type="button"
                      className={`status ${row.shown_status}`}
                      data-coach="status"
                      aria-haspopup="dialog"
                      onClick={() => setWhy(row.exercise_id)}
                    >
                      {/* A softened status has no date of its own to be dated from. */}
                      {formatStatus(
                        row.shown_status,
                        row.shown_status === row.status ? row.since : null,
                      )}{' '}
                      · {t('why.open')}
                      <Icon name="chevronRight" />
                    </button>
                    {worthMarking(row) && <RepsMark trend={worthMarking(row)!} />}
                  </div>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
      {why !== null && (
        <WhySheet exerciseId={why} onClose={() => setWhy(null)} onChanged={reload} />
      )}
    </>
  );
}
