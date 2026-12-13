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
// A change below this share of the result is not drawn as a cliff.
const FLAT_SPAN = 0.1;
// The best sets this far apart (share of the level) are called scattered.
const SCATTER = 0.08;

/**
 * The best set of every workout as dots, and over them the level the verdict is made on.
 * Numbers on the side, dates below, any day on tap.
 */
export function TrendChart({ points, status }: { points: Why['trend']; status: Why['status'] }) {
  const [picked, setPicked] = useState<number>();
  const days = points.map((p) => Date.parse(p.date));
  const values = points.map((p) => p.e1rm);
  const low = Math.min(...values);
  const high = Math.max(...values);
  const span = Math.max(high - low, high * FLAT_SPAN);
  const mid = (high + low) / 2;
  const x = (i: number) =>
    LEFT + ((days[i] - days[0]) / (days[days.length - 1] - days[0] || 1)) * (WIDTH - LEFT - RIGHT);
  const y = (value: number) => TOP + (0.5 - (value - mid) / span) * (HEIGHT - TOP - BOTTOM);

  // Jumping about is what stands behind "no increase" more often than a flat line does.
  const unclear = status === 'holding' || status === 'plateau' || status === 'slow';
  const scattered = unclear && (high - low) / points[points.length - 1].level >= SCATTER;

  const selected = picked ?? points.length - 1;
  const point = points[selected];
  const last = points.length - 1;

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
        <line className="pick" x1={x(selected)} x2={x(selected)} y1={TOP} y2={HEIGHT - BOTTOM} />
        <polyline points={points.map((p, i) => `${x(i)},${y(p.e1rm)}`).join(' ')} />
        <polyline
          className="level"
          points={points.map((p, i) => `${x(i)},${y(p.level)}`).join(' ')}
        />
        {points.map((p, i) => (
          <circle key={p.date} cx={x(i)} cy={y(p.e1rm)} r={i === selected ? 5 : 2.5} />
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
        <small className="meta line">
          {t('trend.levelAt', { level: formatWeight(point.level) })}
        </small>
      </p>
      <p className="hint">{t('trend.how')}</p>
      {scattered && (
        <p>
          {t('trend.scatter', {
            low: formatNumber(Math.round(low)),
            high: formatNumber(Math.round(high)),
          })}
        </p>
      )}
    </div>
  );
}
