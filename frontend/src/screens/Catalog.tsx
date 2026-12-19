import { Fragment, useCallback, useState } from 'react';

import { createFromCatalog, getCatalog, type CatalogProgram, type Program } from '../api/client';
import { Cell, LoadError, Sheet, Skeleton } from '../components';
import { Icon } from '../icons';
import { t, type TranslationKey } from '../i18n';
import { useLoad } from '../useLoad';
import { Adjustments } from './Adjustments';

interface Props {
  /** Stands in for the number of days of the profile, for example by the history. */
  days?: number;
  /** The best fit is shown as a program to take at once, the others under it. */
  featured?: boolean;
  title?: string;
  sub?: string;
  onTaken: (program: Program) => void;
  /** A tap on an exercise of a program opens its card. */
  onOpenExercise?: (id: number) => void;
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

let keptOpen: string | null = null;

/** The mark of a row: the program the user has now, else the best fit at the top. */
function mark(program: CatalogProgram, best: boolean) {
  if (program.is_current) return <span className="status growing">{t('catalog.current')}</span>;
  return best && <span className="status growing">{t('catalog.best')}</span>;
}

/** The ready programs of the catalogue, the best fit first; one is opened and taken. */
export function Catalog({ days, featured, title, sub, onTaken, onOpenExercise }: Props) {
  const { data, error, reload } = useLoad(useCallback(() => getCatalog(days), [days]));
  // The open program is kept: a step to the card of an exercise and back builds this again.
  const [openId, setOpenId] = useState<string | null>(keptOpen);
  const open = data?.find((program) => program.id === openId) ?? null;
  const setOpen = (program: CatalogProgram | null) => {
    keptOpen = program?.id ?? null;
    setOpenId(keptOpen);
  };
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
    <section className="catalog">
      <h2>{title ?? t('catalog.title')}</h2>
      {sub !== '' && <p className="hint">{sub ?? t('catalog.sub')}</p>}
      {error !== undefined && <LoadError onRetry={reload} />}
      {error === undefined && data === undefined && <Skeleton />}
      {data && featured && data[0] && (
        <div className="card assembled" data-coach="catalog">
          <div
            className="card-open"
            role="button"
            tabIndex={0}
            onClick={() => setOpen(data[0])}
            onKeyDown={(event) => {
              if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault();
                setOpen(data[0]);
              }
            }}
          >
            <h2>{data[0].name}</h2>
            <p className="hint">{data[0].tagline}</p>
            <div className="chips tags">
              {data[0].reasons.map((reason) => (
                <span key={reason} className="status growing">
                  {t(`catalog.reason.${reason}` as TranslationKey)}
                </span>
              ))}
            </div>
            <span className="chevron">
              <Icon name="chevronRight" />
            </span>
          </div>
          <button
            type="button"
            className="pin"
            disabled={status === 'taking'}
            onClick={() => take(data[0])}
          >
            {t('catalog.take')}
          </button>
          {status === 'failed' && !open && <p className="error">{t('catalog.failed')}</p>}
        </div>
      )}
      {data && featured && <h3>{t('catalog.others')}</h3>}
      {data && (
        <ul className="group" data-coach="catalog">
          {(featured ? data.slice(1) : data).map((program, index) => (
            <li key={program.id}>
              <Cell
                title={<span className="cell-title">{program.name}</span>}
                sub={`${t('catalog.perWeek', { count: `${program.days_per_week}` })} · ${t(
                  'catalog.minutes',
                  { count: `${average(program.days.map((day) => day.minutes))}` },
                )}`}
                value={mark(program, index === 0 && !featured)}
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
          <div className="fits">
            <div className="chips tags">
              <span className="status">
                {t('catalog.perWeek', { count: `${open.days_per_week}` })}
              </span>
              <span className="status">{t(LEVELS[open.level_from])}</span>
              <span className="status">{target(open.reps_low, open.reps_high, open.sets)}</span>
            </div>
          </div>
          {open.reasons.length > 0 && (
            <div className="fits">
              <small className="hint">{t('catalog.forWhom')}</small>
              <div className="chips tags">
                {open.reasons.map((reason) => (
                  <span key={reason} className="status growing">
                    {t(`catalog.reason.${reason}` as TranslationKey)}
                  </span>
                ))}
              </div>
            </div>
          )}
          <h3>{t('catalog.why')}</h3>
          <p>{open.why}</p>
          {open.days.map((day) => (
            <Fragment key={day.name}>
              <h3>{t('catalog.day', { name: day.name, minutes: `${day.minutes}` })}</h3>
              <ol className="build still">
                {day.exercises.map((item, index) => (
                  <li key={`${item.exercise_id}-${index}`}>
                    {onOpenExercise ? (
                      <button type="button" onClick={() => onOpenExercise(item.exercise_id)}>
                        <span>{String(index + 1).padStart(2, '0')}</span>
                        {item.name}
                      </button>
                    ) : (
                      <>
                        <span>{String(index + 1).padStart(2, '0')}</span>
                        {item.name}
                      </>
                    )}
                  </li>
                ))}
              </ol>
            </Fragment>
          ))}
          <Adjustments adjustments={open.adjustments} />
          {status === 'failed' && <p className="error">{t('catalog.failed')}</p>}
          <button
            type="button"
            className="pin"
            disabled={status === 'taking' || open.is_current}
            onClick={() => take(open)}
          >
            {t(open.is_current ? 'catalog.isCurrent' : 'catalog.take')}
          </button>
        </Sheet>
      )}
    </section>
  );
}
