import { useCallback, useState } from 'react';

import { createFromCatalog, getCatalog, type CatalogProgram, type Program } from '../api/client';
import { Cell, LoadError, Sheet, Skeleton } from '../components';
import { t, type TranslationKey } from '../i18n';
import { useLoad } from '../useLoad';

interface Props {
  /** Stands in for the number of days of the profile, for example by the history. */
  days?: number;
  onTaken: (program: Program) => void;
}

const LEVELS: TranslationKey[] = [
  'catalog.level0',
  'catalog.level1',
  'catalog.level2',
  'catalog.level3',
];

function average(values: number[]): number {
  return Math.round(values.reduce((sum, value) => sum + value, 0) / values.length);
}

function target(low: number, high: number, sets: number): string {
  return low === high
    ? t('catalog.targetFixed', { sets: `${sets}`, reps: `${low}` })
    : t('catalog.target', { sets: `${sets}`, low: `${low}`, high: `${high}` });
}

/** The ready programs of the catalogue, the best fit first; one is opened and taken. */
export function Catalog({ days, onTaken }: Props) {
  const { data, error, reload } = useLoad(useCallback(() => getCatalog(days), [days]));
  const [open, setOpen] = useState<CatalogProgram | null>(null);
  const [status, setStatus] = useState<'idle' | 'taking' | 'failed'>('idle');

  const take = (program: CatalogProgram) => {
    setStatus('taking');
    createFromCatalog(program.id).then(
      (created) => {
        setStatus('idle');
        setOpen(null);
        onTaken(created);
      },
      () => setStatus('failed'),
    );
  };

  return (
    <section>
      <h2>{t('catalog.title')}</h2>
      <p className="hint">{t('catalog.sub')}</p>
      {error !== undefined && <LoadError onRetry={reload} />}
      {error === undefined && data === undefined && <Skeleton />}
      {data && (
        <ul className="group">
          {data.map((program, index) => (
            <li key={program.id}>
              <Cell
                title={<span className="cell-title">{program.name}</span>}
                sub={`${t('catalog.perWeek', { count: `${program.days_per_week}` })} · ${t(
                  'catalog.minutes',
                  { count: `${average(program.days.map((day) => day.minutes))}` },
                )}`}
                value={index === 0 && <span className="status growing">{t('catalog.best')}</span>}
                onClick={() => {
                  setStatus('idle');
                  setOpen(program);
                }}
              />
            </li>
          ))}
        </ul>
      )}
      {open && (
        <Sheet title={open.name} onClose={() => setOpen(null)}>
          <p>{open.tagline}</p>
          <div className="chips tags">
            <span className="status">
              {t('catalog.perWeek', { count: `${open.days_per_week}` })}
            </span>
            <span className="status">{t(LEVELS[open.level_from])}</span>
            <span className="status">{target(open.reps_low, open.reps_high, open.sets)}</span>
            {open.reasons.map((reason) => (
              <span key={reason} className="status growing">
                {t(`catalog.reason.${reason}` as TranslationKey)}
              </span>
            ))}
          </div>
          <h3>{t('catalog.why')}</h3>
          <p>{open.why}</p>
          {open.days.map((day) => (
            <div key={day.name}>
              <h3>{t('catalog.day', { name: day.name, minutes: `${day.minutes}` })}</h3>
              <ol className="build still">
                {day.exercises.map((item, index) => (
                  <li key={`${item.exercise_id}-${index}`}>
                    <span>{String(index + 1).padStart(2, '0')}</span>
                    {item.name}
                  </li>
                ))}
              </ol>
            </div>
          ))}
          <p className="hint">{t('catalog.takeHint')}</p>
          {status === 'failed' && <p className="error">{t('catalog.failed')}</p>}
          <button
            type="button"
            className="pin"
            disabled={status === 'taking'}
            onClick={() => take(open)}
          >
            {t('catalog.take')}
          </button>
        </Sheet>
      )}
    </section>
  );
}
