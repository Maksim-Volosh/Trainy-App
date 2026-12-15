import { formatDate, formatNumber } from '../format';
import { niceStep } from './ExerciseGraph';

export interface ChartPoint {
  id: number | string;
  day: string; // YYYY-MM-DD
  value: number;
}

const WIDTH = 340;
const HEIGHT = 190;
const LEFT = 40;
const RIGHT = 12;
const TOP = 14;
const BOTTOM = 26;
const DAY = 24 * 60 * 60 * 1000;

const parse = (day: string) => {
  const [year, month, date] = day.split('-').map(Number);
  return new Date(year, month - 1, date).getTime();
};

export function LineChart({
  rows,
  picked,
  onPick,
  label,
}: {
  rows: ChartPoint[];
  picked: number;
  onPick: (i: number) => void;
  /** Said to a screen reader: what the line is, with its first and last value. */
  label: string;
}) {
  const values = rows.map((row) => row.value);
  const from = parse(rows[0].day);
  const span = Math.max(parse(rows[rows.length - 1].day) - from, DAY);
  let low = Math.min(...values);
  let high = Math.max(...values);
  const step = niceStep(Math.max(high - low, 2));
  low = Math.floor(low / step) * step;
  high = Math.ceil(high / step) * step;
  if (high === low) high = low + step;
  const ticks: number[] = [];
  for (let v = low; v <= high + step / 2; v += step) ticks.push(v);
  const x = (day: string) => LEFT + ((parse(day) - from) / span) * (WIDTH - LEFT - RIGHT);
  const y = (value: number) => TOP + (1 - (value - low) / (high - low)) * (HEIGHT - TOP - BOTTOM);
  const base = HEIGHT - BOTTOM;
  const pick = (event: React.PointerEvent<SVGSVGElement> | React.MouseEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const at = ((event.clientX - box.left) / box.width) * WIDTH;
    onPick(
      rows.reduce(
        (best, row, i) => (Math.abs(x(row.day) - at) < Math.abs(x(rows[best].day) - at) ? i : best),
        0,
      ),
    );
  };
  const points = rows.map((row) => `${x(row.day)},${y(row.value)}`).join(' ');
  return (
    <svg
      className="xg"
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      role="img"
      aria-label={label}
      onPointerDown={(event) => {
        event.currentTarget.setPointerCapture?.(event.pointerId);
        pick(event);
      }}
      onPointerMove={(event) => (event.buttons > 0 || event.pointerType === 'mouse') && pick(event)}
      onClick={pick}
    >
      {ticks.map((value) => (
        <g key={value}>
          <line className="grid" x1={LEFT} x2={WIDTH - RIGHT} y1={y(value)} y2={y(value)} />
          <text x={LEFT - 6} y={y(value) + 4} textAnchor="end">
            {formatNumber(Math.round(value * 10) / 10)}
          </text>
        </g>
      ))}
      <polygon
        className="area"
        points={`${x(rows[0].day)},${base} ${points} ${x(rows[rows.length - 1].day)},${base}`}
      />
      <line className="pick" x1={x(rows[picked].day)} x2={x(rows[picked].day)} y1={TOP} y2={base} />
      <g style={{ color: 'var(--accent)' }}>
        <polyline className="line" points={points} />
        {rows.map((row, i) =>
          rows.length <= 40 || i === picked ? (
            <circle
              key={row.id}
              cx={x(row.day)}
              cy={y(row.value)}
              r={i === picked ? 5 : 4}
              className={i === picked ? 'on' : undefined}
            />
          ) : null,
        )}
      </g>
      <text x={LEFT} y={HEIGHT - 6} textAnchor="start">
        {formatDate(rows[0].day)}
      </text>
      <text x={WIDTH - RIGHT} y={HEIGHT - 6} textAnchor="end">
        {formatDate(rows[rows.length - 1].day)}
      </text>
    </svg>
  );
}
