import { t } from '../i18n';
import type { ChartId } from './types';

interface Bar {
  label: string;
  value: number;
  /** The text at the end of the bar. */
  text: string;
}

const W = 320;
const LEFT = 64;
const RIGHT = 56;
const ROW = 34;

/** Horizontal bars from zero: one series, one colour, the values written at the ends. */
function Bars({
  bars,
  max,
  title,
  note,
}: {
  bars: Bar[];
  max: number;
  title: string;
  note: string;
}) {
  const height = bars.length * ROW + 4;
  const span = W - LEFT - RIGHT;
  const summary = `${title}: ${bars.map((b) => `${b.label} ${b.text}`).join(', ')}`;
  return (
    <figure className="know-chart">
      <figcaption>{title}</figcaption>
      <svg viewBox={`0 0 ${W} ${height}`} role="img" aria-label={summary}>
        <title>{summary}</title>
        {bars.map((bar, index) => {
          const y = index * ROW + 4;
          const width = Math.max(4, (bar.value / max) * span);
          return (
            <g key={bar.label}>
              <text x={0} y={y + 14} className="know-chart-label">
                {bar.label}
              </text>
              <rect x={LEFT} y={y} width={width} height={20} rx={4} className="know-chart-bar" />
              <text x={LEFT + width + 8} y={y + 15} className="know-chart-value">
                {bar.text}
              </text>
            </g>
          );
        })}
      </svg>
      <p className="know-chart-note">{note}</p>
    </figure>
  );
}

/** The idea only: the first sets give most, later ones less. Not measured data. */
function Returns() {
  const points = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => ({
    x: 16 + n * 28,
    y: 128 - 108 * (1 - Math.exp(-n / 3.2)),
  }));
  const line = points
    .map((p, i) => `${i ? 'L' : 'M'}${p.x.toFixed(1)} ${p.y.toFixed(1)}`)
    .join(' ');
  const summary = t('knowledge.chart.returns.alt');
  return (
    <figure className="know-chart">
      <figcaption>
        {t('knowledge.chart.returns')} <small>({t('knowledge.chart.scheme')})</small>
      </figcaption>
      <svg viewBox="0 0 320 160" role="img" aria-label={summary}>
        <title>{summary}</title>
        <line x1={16} y1={128} x2={304} y2={128} className="know-chart-axis" />
        <line x1={16} y1={16} x2={16} y2={128} className="know-chart-axis" />
        <path d={line} className="know-chart-line" fill="none" />
        <text x={304} y={148} textAnchor="end" className="know-chart-label">
          {t('knowledge.chart.returns.x')}
        </text>
        <text x={22} y={26} className="know-chart-label">
          {t('knowledge.chart.returns.y')}
        </text>
      </svg>
      <p className="know-chart-note">{t('knowledge.chart.returns.note')}</p>
    </figure>
  );
}

/** Small figures inside articles. */
export function Chart({ id }: { id: ChartId }) {
  if (id === 'protein') {
    return (
      <Bars
        title={t('knowledge.chart.protein')}
        note={t('knowledge.chart.protein.note')}
        max={120}
        bars={[
          { label: t('knowledge.chart.hours', { count: '4' }), value: 50, text: '+50%' },
          { label: t('knowledge.chart.hours', { count: '24' }), value: 109, text: '+109%' },
          {
            label: t('knowledge.chart.hours', { count: '36' }),
            value: 14,
            text: t('knowledge.chart.nearNormal'),
          },
        ]}
      />
    );
  }
  if (id === 'fatigue') {
    const values = [100, 70, 55, 50, 45, 45];
    return (
      <Bars
        title={t('knowledge.chart.fatigue')}
        note={t('knowledge.chart.fatigue.note')}
        max={100}
        bars={values.map((value, i) => ({
          label: t('knowledge.chart.set', { count: `${i + 1}` }),
          value,
          text: `${value}%`,
        }))}
      />
    );
  }
  return <Returns />;
}
