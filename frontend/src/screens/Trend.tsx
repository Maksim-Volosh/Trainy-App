import { useState, type MouseEvent } from 'react';

import type { Why } from '../api/client';
import { formatDate, formatNumber, formatWeight } from '../format';
import { t } from '../i18n';

const WIDTH = 320;
const HEIGHT = 130;
const LEFT = 36;
const RIGHT = 8;
const TOP = 10;
const BOTTOM = 24;
// A change below this share of the level is not drawn as a cliff and not called a change.
const FLAT_SPAN = 0.1;
const SAME_PERCENT = 3;

/** The level the verdict is judged by: numbers on the side, dates below, any point on tap. */
export function TrendChart({ trend }: { trend: NonNullable<Why['trend']> }) {
  const [picked, setPicked] = useState<number>();
  const { points, change_percent: change, since } = trend;
  const days = points.map((p) => Date.parse(p.date));
  const values = points.map((p) => p.e1rm);
  const low = Math.min(...values);
  const high = Math.max(...values);
  const span = Math.max(high - low, high * FLAT_SPAN);
  const mid = (high + low) / 2;
  const x = (i: number) =>
    LEFT + ((days[i] - days[0]) / (days[days.length - 1] - days[0] || 1)) * (WIDTH - LEFT - RIGHT);
  const y = (value: number) => TOP + (0.5 - (value - mid) / span) * (HEIGHT - TOP - BOTTOM);

  const selected = picked ?? points.length - 1;
  const point = points[selected];
  const last = points.length - 1;
  const then = points.findIndex((p) => p.date === since);

  const pick = (event: MouseEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const at = ((event.clientX - box.left) / box.width) * WIDTH;
    setPicked(
      points.reduce((best, _, i) => (Math.abs(x(i) - at) < Math.abs(x(best) - at) ? i : best), 0),
    );
  };

  const set = `${formatWeight(point.weight)} × ${point.reps}`;
  // A rise at the end that only brings back what was there before looks like growth.
  const dip = then >= 0 ? Math.min(...values.slice(then)) : 0;
  const back =
    change !== null &&
    Math.abs(change) < SAME_PERCENT &&
    then >= 0 &&
    dip < values[then] * 0.97 &&
    values[last] > dip * 1.02;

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
        <line className="pick" x1={x(selected)} x2={x(selected)} y1={TOP} y2={HEIGHT - BOTTOM} />
        <polyline points={points.map((p, i) => `${x(i)},${y(p.e1rm)}`).join(' ')} />
        {points.map((p, i) => (
          <circle key={p.date} cx={x(i)} cy={y(p.e1rm)} r={i === selected ? 5 : 2.5} />
        ))}
        {then >= 0 && <circle className="then" cx={x(then)} cy={y(values[then])} r={7} />}
        <text x={LEFT} y={HEIGHT - 6}>
          {formatDate(points[0].date)}
        </text>
        <text x={WIDTH - RIGHT} y={HEIGHT - 6} textAnchor="end">
          {formatDate(points[last].date)}
        </text>
      </svg>
      <p className="trend-point" aria-live="polite">
        {t('trend.point', { date: formatDate(point.date), level: formatWeight(point.e1rm) })}
        <small className="meta line">
          {t('trend.set', { set, date: formatDate(point.set_date) })}
        </small>
      </p>
      {back && <p>{t('trend.back')}</p>}
      <p className="hint">{t('trend.tap')}</p>
    </div>
  );
}
