import { useState, type MouseEvent } from 'react';

import type { Why } from '../api/client';
import { formatDate, formatNumber, formatWeight } from '../format';
import { t } from '../i18n';

const WIDTH = 320;
const HEIGHT = 130;
const LEFT = 36;
const RIGHT = 8;
const TOP = 24;
const BOTTOM = 24;
// A change below this share of the result is not drawn as a cliff.
const FLAT_SPAN = 0.1;
// The best sets this far apart (share of the highest) are called scattered.
const SCATTER = 0.08;

/** Jumping about explains "no increase" better than a flat line does. */
export function isScattered(points: Why['trend'], status: Why['status']): boolean {
  if (status !== 'holding' && status !== 'plateau') return false;
  const values = points.map((p) => p.e1rm);
  const high = Math.max(...values);
  return points.length > 0 && (high - Math.min(...values)) / high >= SCATTER;
}

/** The best set of every workout, evenly spaced: numbers on the side, dates below, any day on tap. */
export function TrendChart({
  points,
  window = 0,
  then = null,
  now = null,
}: {
  points: Why['trend'];
  /** Workouts in each compared group; the two groups are drawn as bands. */
  window?: number;
  then?: Why['then'];
  now?: Why['now'];
}) {
  const [picked, setPicked] = useState<number>();
  const values = points.map((p) => p.e1rm);
  const low = Math.min(...values);
  const high = Math.max(...values);
  const span = Math.max(high - low, high * FLAT_SPAN);
  const mid = (high + low) / 2;
  // Every workout the same distance from the next: the groups stay as wide as each other.
  const x = (i: number) => LEFT + (i / (points.length - 1 || 1)) * (WIDTH - LEFT - RIGHT);
  const y = (value: number) => TOP + (0.5 - (value - mid) / span) * (HEIGHT - TOP - BOTTOM);

  // The two groups the verdict compares: the latest workouts and as many before them.
  const last = points.length - 1;
  // The "before" group ends at the workout the verdict compares with.
  const thenLast = then ? points.findIndex((p) => p.date === then.day) : -1;
  const groups =
    window > 0 && then && now && thenLast >= window - 1 && thenLast <= last - window
      ? [
          { key: 'then', from: thenLast - window + 1, level: then.level, label: t('trend.then') },
          { key: 'now', from: last - window + 1, level: now.level, label: t('trend.now') },
        ]
      : [];
  const inGroup = (i: number) => groups.some((g) => i >= g.from && i < g.from + window);

  const selected = picked ?? points.length - 1;
  const point = points[selected];

  const pick = (event: MouseEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const at = ((event.clientX - box.left) / box.width) * WIDTH;
    setPicked(
      points.reduce((best, _, i) => (Math.abs(x(i) - at) < Math.abs(x(best) - at) ? i : best), 0),
    );
  };

  return (
    <div className="trend">
      <h3>{t('trend.title')}</h3>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label={t('trend.title')}
        onClick={pick}
      >
        {[...new Set([high, low])].map((value) => (
          <g key={value}>
            <line className="grid" x1={LEFT} x2={WIDTH - RIGHT} y1={y(value)} y2={y(value)} />
            <text x={LEFT - 6} y={y(value) + 4} textAnchor="end">
              {formatNumber(Math.round(value))}
            </text>
          </g>
        ))}
        {groups.map((group) => {
          const to = group.key === 'then' ? group.from + window - 1 : last;
          const left = (x(group.from) + (group.from > 0 ? x(group.from - 1) : x(group.from))) / 2;
          const right = (x(to) + (to < last ? x(to + 1) : x(to))) / 2;
          return (
            <g key={group.key} className={`band ${group.key}`}>
              <rect x={left} y={TOP - 4} width={right - left} height={HEIGHT - BOTTOM - TOP + 4} />
              <line x1={left} x2={right} y1={y(group.level)} y2={y(group.level)} />
              <text
                x={group.key === 'then' ? left + 4 : right - 4}
                y={TOP - 10}
                textAnchor={group.key === 'then' ? 'start' : 'end'}
              >
                {group.label} {formatNumber(Math.round(group.level * 10) / 10)}
              </text>
            </g>
          );
        })}
        <line className="pick" x1={x(selected)} x2={x(selected)} y1={TOP} y2={HEIGHT - BOTTOM} />
        <polyline points={points.map((p, i) => `${x(i)},${y(p.e1rm)}`).join(' ')} />
        {points.map((p, i) => (
          <circle
            key={p.date}
            className={groups.length > 0 && !inGroup(i) ? 'dim' : undefined}
            cx={x(i)}
            cy={y(p.e1rm)}
            r={i === selected ? 5 : 2.5}
          />
        ))}
        <text x={LEFT} y={HEIGHT - 6}>
          {formatDate(points[0].date)}
        </text>
        <text x={WIDTH - RIGHT} y={HEIGHT - 6} textAnchor="end">
          {formatDate(points[last].date)}
        </text>
      </svg>
      <p className="trend-point" aria-live="polite">
        {t('trend.point', {
          date: formatDate(point.date),
          set: `${formatWeight(point.weight)} × ${point.reps}`,
        })}
        <small className="meta line">{t('trend.level', { level: formatWeight(point.e1rm) })}</small>
      </p>
    </div>
  );
}
