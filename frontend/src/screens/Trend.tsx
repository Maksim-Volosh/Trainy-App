import type { Exercise } from '../api/client';
import { formatNumber } from '../format';
import { t } from '../i18n';

const WIDTH = 300;
const HEIGHT = 60;
const EDGE = 4;
const DOTS = 5;

/** The best estimated maximum of each workout over the last months, as one line. */
export function TrendChart({ trend }: { trend: NonNullable<Exercise['trend']> }) {
  const days = trend.points.map((p) => Date.parse(p.date));
  const values = trend.points.map((p) => p.e1rm);
  const low = Math.min(...values);
  // A flat line goes through the middle; noise is not stretched into hills.
  const span = Math.max(Math.max(...values) - low, low * 0.05);
  const mid = (Math.max(...values) + low) / 2;
  const places = values.map((value, i) => [
    EDGE + ((days[i] - days[0]) / (days[days.length - 1] - days[0] || 1)) * (WIDTH - 2 * EDGE),
    HEIGHT / 2 - ((value - mid) / span) * (HEIGHT - 2 * EDGE),
  ]);
  const change = trend.change_percent;
  const weeks = `${trend.weeks}`;
  const text = change
    ? t('trend.change', {
        change: `${change > 0 ? '+' : '−'}${formatNumber(Math.abs(change))}`,
        weeks,
      })
    : t('trend.same', { weeks });
  return (
    <>
      <svg className="trend" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label={text}>
        <polyline points={places.map((p) => p.join(',')).join(' ')} />
        {places.slice(-DOTS).map(([x, y]) => (
          <circle key={x} cx={x} cy={y} r={3} />
        ))}
      </svg>
      <p className="hint">{text}</p>
    </>
  );
}
