import { useState } from 'react';

import type { MuscleProgress, MuscleTrend, MuscleVolume } from '../api/client';
import { formatNumber } from '../format';
import { ShareButton } from '../ShareButton';
import { getUnit, toDisplay } from '../units';
import { locale, t } from '../i18n';
import { ArticleLink } from '../knowledge/ArticleLink';

const rangeFormat = new Intl.DateTimeFormat(locale(), { day: 'numeric', month: 'short' });
const shortFormat = new Intl.DateTimeFormat(locale(), { day: 'numeric', month: 'numeric' });

const parse = (day: string) => {
  const [year, month, date] = day.split('-').map(Number);
  return new Date(year, month - 1, date);
};
const plus = (day: Date, days: number) =>
  new Date(day.getFullYear(), day.getMonth(), day.getDate() + days);

const round = (value: number) => Math.round(value * 10) / 10;

/** Volume is the weight lifted in total, in kilograms: "21 200 кг". */
export function formatVolume(kilos: number): string {
  return t('mus.kg', { count: formatNumber(Math.round(toDisplay(kilos))) });
}

/** The same in tonnes without the unit, for the narrow columns of a chart. */
const inTonnes = (kilos: number) => formatNumber(Math.round(toDisplay(kilos) / 100) / 10);

function Chart({
  values,
  weeks,
  at,
  format,
}: {
  values: number[];
  weeks: string[];
  at: number;
  format: (value: number) => string;
}) {
  const top = Math.max(...values, 1);
  return (
    <div className="mus-chart">
      {values.map((value, index) => (
        <div key={weeks[index]} className={index === at ? 'on' : undefined}>
          <small>{value > 0 && (index === at || value === top) ? format(value) : ''}</small>
          <span>
            <i style={{ height: `${value > 0 ? Math.max(6, (value / top) * 100) : 0}%` }} />
          </span>
          <small>{shortFormat.format(parse(weeks[index]))}</small>
        </div>
      ))}
    </div>
  );
}

/** The sets a week per muscle that studies usually name; a guide, shown as a grey band. */
const USUAL_FROM = 4;
const USUAL_TO = 10;

function Row({
  trend,
  goal,
  at,
  weeks,
  open,
  onToggle,
}: {
  trend: MuscleTrend;
  goal: number | null;
  at: number;
  weeks: string[];
  open: boolean;
  onToggle: () => void;
}) {
  const done = trend.sets[at];
  const volume = trend.load[at];
  // The scale always reaches the top of the usual range, so that the grey band fits on it.
  const scale = Math.max(done, goal ?? 0, USUAL_TO);
  return (
    <li className="mus-row">
      <button type="button" aria-expanded={open} onClick={onToggle}>
        <span className="mus-name">
          <strong>{t(`muscle.${trend.muscle}`)}</strong>
          <span className={goal !== null && done >= goal ? 'done' : undefined}>
            {goal === null
              ? t('mus.count', { done: formatNumber(round(done)) })
              : t('mus.of', { done: formatNumber(round(done)), goal: formatNumber(round(goal)) })}
          </span>
        </span>
        <span className="mus-bar" title={t('mus.usual')}>
          <b
            aria-hidden="true"
            style={{
              left: `${(USUAL_FROM / scale) * 100}%`,
              width: `${((USUAL_TO - USUAL_FROM) / scale) * 100}%`,
            }}
          />
          <span
            className={goal !== null && done >= goal ? 'full' : undefined}
            style={{ width: `${(done / scale) * 100}%` }}
          />
          {goal !== null && <i style={{ left: `${(goal / scale) * 100}%` }} />}
        </span>
        {volume > 0 && <small>{t('mus.volume', { value: formatVolume(volume) })}</small>}
      </button>
      {open && (
        <div className="mus-more">
          <h3>{t('mus.setsByWeek')}</h3>
          <Chart values={trend.sets} weeks={weeks} at={at} format={(v) => `${round(v)}`} />
          <h3>{t(getUnit() === 'kg' ? 'mus.volumeByWeek' : 'mus.volumeByWeekLb')}</h3>
          <Chart values={trend.load} weeks={weeks} at={at} format={inTonnes} />
          {trend.top.length > 0 && (
            <>
              <h3>{t('mus.exercises')}</h3>
              <ul className="list">
                {trend.top.map((row) => (
                  <li key={row.exercise_id} className="week-row">
                    <span>{row.name}</span>
                    <small>{t('mus.sets', { count: formatNumber(round(row.sets)) })}</small>
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}
    </li>
  );
}

/** Sets and volume of every muscle in a week, against the plan; the weeks can be leafed through. */
export function MuscleWeek({
  progress,
  volume,
}: {
  progress: MuscleProgress;
  volume: MuscleVolume[];
}) {
  const last = progress.weeks.length - 1;
  const [at, setAt] = useState(last);
  const [open, setOpen] = useState<string>();
  const [help, setHelp] = useState(false);
  if (last < 0) return null;
  const goals = new Map(volume.map((m) => [m.muscle, m.target ?? m.planned]));
  const start = parse(progress.weeks[at]);
  const worked = progress.muscles.filter((m) => m.sets[at] > 0 || (goals.get(m.muscle) ?? 0) > 0);
  const idle = progress.muscles.filter((m) => !worked.includes(m));
  const rest = worked.some((m) => goals.get(m.muscle) != null);
  const total = worked.reduce((sum, m) => sum + m.sets[at], 0);
  const kilos = worked.reduce((sum, m) => sum + m.load[at], 0);

  return (
    <section className="card">
      <div className="mus-week">
        <button
          type="button"
          className="icon"
          aria-label={t('mus.earlier')}
          disabled={at === 0}
          onClick={() => setAt(at - 1)}
        >
          ‹
        </button>
        <div>
          <strong>{at === last ? t('mus.thisWeek') : t('mus.week')}</strong>
          <small>
            {rangeFormat.format(start)} – {rangeFormat.format(plus(start, 6))}
          </small>
        </div>
        <button
          type="button"
          className="icon"
          aria-label={t('mus.later')}
          disabled={at === last}
          onClick={() => setAt(at + 1)}
        >
          ›
        </button>
      </div>
      {worked.length === 0 ? (
        <p className="hint">{t('mus.empty')}</p>
      ) : (
        <>
          <p className="mus-total">
            <span>
              <strong>{formatNumber(round(total))}</strong> {t('mus.setsWord')}
            </span>
            <span>
              {t('mus.volumeWord')} <strong>{formatVolume(kilos)}</strong>
            </span>
          </p>
          <ul className="mus-list">
            {worked.map((m) => (
              <Row
                key={m.muscle}
                trend={m}
                goal={goals.get(m.muscle) ?? null}
                at={at}
                weeks={progress.weeks}
                open={open === m.muscle}
                onToggle={() => setOpen(open === m.muscle ? undefined : m.muscle)}
              />
            ))}
          </ul>
          {rest && <small className="hint">{t('mus.planMark')}</small>}
          {idle.length > 0 && (
            <small className="hint">
              {t('mus.idle', {
                muscles: idle.map((m) => t(`muscle.${m.muscle}`).toLowerCase()).join(', '),
              })}
            </small>
          )}
          <button
            type="button"
            className="link start"
            aria-expanded={help}
            onClick={() => setHelp(!help)}
          >
            {t('mus.whatIsVolume')}
          </button>
          <small className="hint">{t('mus.usual')}</small>
          {help && <p className="hint">{t('mus.volumeHelp')}</p>}
          <p className="hint">{t('mus.startSmall')}</p>
          <ArticleLink id="how-many-sets" />
        </>
      )}
      {worked.length > 0 && total > 0 && (
        <ShareButton
          card={{
            kind: 'period',
            label: t('share.week'),
            heading: t('share.muscles'),
            title: `${rangeFormat.format(start)} – ${rangeFormat.format(plus(start, 6))}`,
            stats: [
              [formatNumber(round(total)), t('done.sets')],
              [formatNumber(Math.round(toDisplay(kilos))), t('share.volumeKg')],
            ],
            rows: [...worked]
              .sort((a, b) => b.sets[at] - a.sets[at])
              .filter((m) => m.sets[at] > 0)
              .map((m) => ({
                name: t(`muscle.${m.muscle}`),
                result: t('mus.sets', { count: formatNumber(round(m.sets[at])) }),
              })),
          }}
        />
      )}
    </section>
  );
}
