import { useCallback, useState } from 'react';

import { getExerciseGraph, type ExerciseGraph as Graph, type GraphPoint } from '../api/client';
import { LoadError, Skeleton } from '../components';
import { formatDate, formatNumber, formatWeight, weightText } from '../format';
import { toDisplay } from '../units';
import { countForm, t } from '../i18n';
import { useLoad } from '../useLoad';

type Metric = 'estimate' | 'weight' | 'volume' | 'reps' | 'byReps';
type Period = '1m' | '3m' | '6m' | '1y' | 'all';

const METRICS: Metric[] = ['estimate', 'weight', 'volume', 'reps', 'byReps'];
const PERIODS: [Period, number | null][] = [
  ['1m', 30],
  ['3m', 91],
  ['6m', 182],
  ['1y', 365],
  ['all', null],
];

const WIDTH = 340;
const HEIGHT = 210;
const LEFT = 40;
const RIGHT = 12;
const TOP = 14;
const BOTTOM = 26;
const DAY = 24 * 60 * 60 * 1000;
// With more points than this only the chosen one gets a marker.
const DENSE = 40;

const parse = (day: string) => {
  const [year, month, date] = day.split('-').map(Number);
  return new Date(year, month - 1, date).getTime();
};

interface Dot {
  index: number; // of the workout among the shown ones
  value: number;
}

interface Series {
  key: string;
  color: string;
  label: string | null; // the repetitions of a "weight for repetitions" line
  dots: Dot[];
}

// Categorical order of the data-viz palette, checked on the dark surface of the app.
const COLORS = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b'];

/** The value of a metric at a point; none when the workout has nothing to say for it. */
export function valueOf(point: GraphPoint, metric: Metric, reps: number): number | null {
  switch (metric) {
    case 'estimate':
      return point.estimate;
    case 'weight':
      return point.weight;
    case 'volume':
      return point.volume;
    case 'reps':
      return point.reps;
    case 'byReps':
      return point.best_by_reps.find((row) => row.reps === reps)?.weight ?? null;
  }
}

/** The colour of a repetition count stays the same whichever lines are shown. */
const colorOf = (options: number[], count: number) =>
  COLORS[options.indexOf(count) % COLORS.length];

/** A round step so that about four lines fit the range. */
export function niceStep(range: number): number {
  const raw = range / 4;
  const power = 10 ** Math.floor(Math.log10(raw));
  const unit = raw / power;
  return (unit <= 1 ? 1 : unit <= 2 ? 2 : unit <= 5 ? 5 : 10) * power;
}

function format(metric: Metric, value: number): string {
  if (metric === 'reps') return t('graph.unitReps', { count: formatNumber(value) });
  if (metric === 'volume') return t('mus.kg', { count: formatNumber(Math.round(value)) });
  return t('weight.kg', { weight: formatNumber(Math.round(value * 10) / 10) });
}

function Chart({
  days,
  series,
  metric,
  picked,
  onPick,
}: {
  days: GraphPoint[];
  series: Series[];
  metric: Metric;
  picked: number;
  onPick: (index: number) => void;
}) {
  const values = series.flatMap((one) => one.dots.map((d) => d.value));
  const from = parse(days[0].day);
  const to = parse(days[days.length - 1].day);
  const span = Math.max(to - from, DAY);
  let low = Math.min(...values);
  let high = Math.max(...values);
  // A count or a volume is read from zero; strength only needs to show its own movement.
  if (metric === 'volume' || metric === 'reps') low = Math.min(low, 0);
  const step = niceStep(Math.max(high - low, Math.abs(high) * 0.1, 1));
  low = Math.floor(low / step) * step;
  high = Math.ceil(high / step) * step;
  if (high === low) high = low + step;
  const ticks: number[] = [];
  for (let v = low; v <= high + step / 2; v += step) ticks.push(v);

  const x = (day: string) =>
    days.length === 1
      ? (LEFT + WIDTH - RIGHT) / 2
      : LEFT + ((parse(day) - from) / span) * (WIDTH - LEFT - RIGHT);
  const y = (value: number) => TOP + (1 - (value - low) / (high - low)) * (HEIGHT - TOP - BOTTOM);
  const base = HEIGHT - BOTTOM;
  const pick = (event: React.PointerEvent<SVGSVGElement> | React.MouseEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const at = ((event.clientX - box.left) / box.width) * WIDTH;
    onPick(
      days.reduce(
        (best, d, i) => (Math.abs(x(d.day) - at) < Math.abs(x(days[best].day) - at) ? i : best),
        0,
      ),
    );
  };
  const middle = days.length > 2 ? new Date(from + span / 2) : null;
  const single = series.length === 1 ? series[0] : null;
  const label = series.map((one) => one.label ?? t(`graph.${metric}`)).join(', ');

  return (
    <svg
      className="xg"
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      role="img"
      aria-label={`${label}: ${format(metric, values[0])} → ${format(metric, values[values.length - 1])}`}
      onPointerDown={(event) => {
        event.currentTarget.setPointerCapture?.(event.pointerId);
        pick(event);
      }}
      // A finger or a held button scrubs along the workouts; a bare mouse just hovers.
      onPointerMove={(event) => (event.buttons > 0 || event.pointerType === 'mouse') && pick(event)}
      onClick={pick}
    >
      <defs>
        <linearGradient id="xg-fill" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor="var(--accent)" stopOpacity="0.12" />
          <stop offset="100%" stopColor="var(--accent)" stopOpacity="0" />
        </linearGradient>
      </defs>
      {ticks.map((value) => (
        <g key={value}>
          <line className="grid" x1={LEFT} x2={WIDTH - RIGHT} y1={y(value)} y2={y(value)} />
          <text x={LEFT - 6} y={y(value) + 4} textAnchor="end">
            {formatNumber(Math.round(value * 10) / 10)}
          </text>
        </g>
      ))}
      {single && single.dots.length > 1 && (
        <polygon
          className="area"
          points={`${x(days[single.dots[0].index].day)},${base} ${single.dots.map((d) => `${x(days[d.index].day)},${y(d.value)}`).join(' ')} ${x(days[single.dots[single.dots.length - 1].index].day)},${base}`}
        />
      )}
      <line className="pick" x1={x(days[picked].day)} x2={x(days[picked].day)} y1={TOP} y2={base} />
      {series.map((one) => (
        <g key={one.key} style={{ color: one.color }}>
          <polyline
            className="line"
            points={one.dots.map((d) => `${x(days[d.index].day)},${y(d.value)}`).join(' ')}
          />
          {/* More reps than before at the same weight: a ring that a flat line does not show. */}
          {series.length === 1 &&
            one.dots.map((d) =>
              days[d.index].win ? (
                <circle
                  key={`win-${d.index}`}
                  cx={x(days[d.index].day)}
                  cy={y(d.value)}
                  r={8}
                  className="win"
                />
              ) : null,
            )}
          {one.dots.map((d) =>
            d.index === picked || days.length <= DENSE ? (
              <circle
                key={d.index}
                cx={x(days[d.index].day)}
                cy={y(d.value)}
                r={d.index === picked ? 5 : 4}
                className={
                  [d.index === picked && 'on', days[d.index].light_week && 'light']
                    .filter(Boolean)
                    .join(' ') || undefined
                }
              />
            ) : null,
          )}
        </g>
      ))}
      <text x={LEFT} y={HEIGHT - 6} textAnchor="start">
        {formatDate(days[0].day)}
      </text>
      {middle && (
        <text x={(LEFT + WIDTH - RIGHT) / 2} y={HEIGHT - 6} textAnchor="middle">
          {formatDate(`${middle.getFullYear()}-${middle.getMonth() + 1}-${middle.getDate()}`)}
        </text>
      )}
      {days.length > 1 && (
        <text x={WIDTH - RIGHT} y={HEIGHT - 6} textAnchor="end">
          {formatDate(days[days.length - 1].day)}
        </text>
      )}
    </svg>
  );
}

const setText = (weight: number, reps: number) => `${weightText(weight)}×${reps}`;

/** What the figure under the finger was made of. */
function Source({ point, metric }: { point: GraphPoint; metric: Metric }) {
  if (metric === 'estimate' && point.estimate_from) {
    const { weight, reps } = point.estimate_from;
    return (
      <p className="hint xg-from">
        {t('graph.fromEstimate', {
          set: setText(weight, reps),
          weight: weightText(weight),
          reps: String(reps),
        })}
      </p>
    );
  }
  if (point.sets.length === 0) return null;
  return (
    <p className="hint xg-from">
      {t('graph.fromSets', { sets: point.sets.map((s) => setText(s.weight, s.reps)).join(', ') })}
    </p>
  );
}

export function ExerciseGraph({
  id,
  version,
  onOpen,
}: {
  id: number;
  version: number;
  onOpen: (workoutId: number) => void;
}) {
  const [metric, setMetric] = useState<Metric>('estimate');
  const [period, setPeriod] = useState<Period>('3m');
  const [shown, setShown] = useState<number[]>();
  const [picked, setPicked] = useState<number>();
  const load = useCallback(() => {
    void version;
    return getExerciseGraph(id);
  }, [id, version]);
  const { data, error, reload } = useLoad<Graph>(load);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  if (data.points.length === 0) return <p className="hint">{t('graph.empty')}</p>;

  // The repetition counts that get a line: the commonest ones, each with its own colour.
  const counts = new Map<number, number>();
  data.points.forEach((p) =>
    p.best_by_reps.forEach((r) => counts.set(r.reps, (counts.get(r.reps) ?? 0) + 1)),
  );
  const common = [...counts.entries()].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, 5);
  const options = common.map(([count]) => count).sort((a, b) => a - b);
  const chosen = shown ?? common.slice(0, 3).map(([count]) => count);

  const span = PERIODS.find(([name]) => name === period)?.[1] ?? null;
  const last = parse(data.points[data.points.length - 1].day);
  const since = span === null ? 0 : last - span * DAY;
  const days = data.points.filter((p) => parse(p.day) >= since);
  const lines: [string, string | null, number | null, string][] =
    metric === 'byReps'
      ? options
          .filter((count) => chosen.includes(count))
          .map((count) => [
            `r${count}`,
            t('graph.unitReps', { count: String(count) }),
            count,
            colorOf(options, count),
          ])
      : [[metric, null, null, 'var(--accent)']];
  const series: Series[] = lines
    .map(([key, label, count, color]) => ({
      key,
      color,
      label,
      dots: days.flatMap((point, index) => {
        const value = valueOf(point, metric, count ?? 0);
        // Weights are drawn in the unit the user chose.
        return value !== null
          ? [{ index, value: metric === 'reps' ? value : toDisplay(value) }]
          : [];
      }),
    }))
    .filter((one) => one.dots.length > 0);
  const at = days.length === 0 ? 0 : Math.min(picked ?? days.length - 1, days.length - 1);
  const best = series.reduce(
    (top, one) => one.dots.reduce((m, d) => (d.value > m ? d.value : m), top),
    -Infinity,
  );
  const toggle = (count: number) => {
    setShown(
      chosen.includes(count)
        ? chosen.length > 1
          ? chosen.filter((c) => c !== count)
          : chosen
        : [...chosen, count],
    );
  };

  return (
    <>
      <div className="chips scroll" role="group" aria-label={t('exerciseHistory.tabGraph')}>
        {METRICS.map((name) => (
          <button
            key={name}
            type="button"
            className="chip"
            aria-pressed={metric === name}
            onClick={() => {
              setMetric(name);
              setPicked(undefined);
            }}
          >
            {t(`graph.${name}`)}
          </button>
        ))}
      </div>
      <p className="hint">{t(`graph.${metric}Hint`)}</p>
      {metric === 'byReps' && (
        <div className="chips" role="group" aria-label={t('graph.repsCount')}>
          {options.map((count) => (
            <button
              key={count}
              type="button"
              className="chip with-dot"
              aria-pressed={chosen.includes(count)}
              onClick={() => toggle(count)}
            >
              <i style={{ background: colorOf(options, count) }} aria-hidden="true" />
              {t('graph.unitReps', { count: String(count) })}
            </button>
          ))}
        </div>
      )}
      <div className="chips five" role="group">
        {PERIODS.map(([name]) => (
          <button
            key={name}
            type="button"
            className="chip"
            aria-pressed={period === name}
            onClick={() => {
              setPeriod(name);
              setPicked(undefined);
            }}
          >
            {t(`graph.p${name === 'all' ? 'All' : name}`)}
          </button>
        ))}
      </div>
      {series.length === 0 ? (
        <p className="hint">{t('graph.emptyPeriod')}</p>
      ) : (
        <section className="card">
          <Chart days={days} series={series} metric={metric} picked={at} onPick={setPicked} />
          <p className="xg-value" aria-live="polite">
            <strong>
              {series.length === 1
                ? (() => {
                    const dot = series[0].dots.find((d) => d.index === at);
                    return dot ? format(metric, dot.value) : '—';
                  })()
                : ''}
            </strong>
            <span>
              {formatDate(days[at].day)}
              {days[at].light_week && ` · ${t('lightWeek.mark')}`}
            </span>
          </p>
          {series.length > 1 && (
            <ul className="xg-rows">
              {series.map((one) => {
                const dot = one.dots.find((d) => d.index === at);
                return (
                  <li key={one.key}>
                    <i style={{ background: one.color }} aria-hidden="true" />
                    <span>{one.label}</span>
                    <strong>{dot ? format(metric, dot.value) : '—'}</strong>
                  </li>
                );
              })}
            </ul>
          )}
          {series.length === 1 && days[at].win && (
            <p className="hint xg-win">
              {t('graph.win', {
                weight: formatWeight(days[at].win.weight),
                then: `${days[at].win.then}`,
                now: `${days[at].win.now}`,
                reps: t(`reps.${countForm(days[at].win.now)}`),
              })}
            </p>
          )}
          <Source point={days[at]} metric={metric} />
          {days.some((day) => day.light_week) && <p className="hint xg-from">{t('graph.light')}</p>}
          <p className="week-row">
            <small>{t('graph.best')}</small>
            <small>{format(metric, best)}</small>
          </p>
          {days[at].workout_id !== null && (
            <button
              type="button"
              className="secondary"
              onClick={() => onOpen(days[at].workout_id as number)}
            >
              {t('graph.open')}
            </button>
          )}
        </section>
      )}
    </>
  );
}
