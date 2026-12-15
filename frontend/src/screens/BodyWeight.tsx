import { useCallback, useEffect, useState, type FormEvent } from 'react';

import { addBodyWeight, deleteBodyWeight, getBodyWeights, type BodyWeight } from '../api/client';
import { Cell, LoadError, Skeleton } from '../components';
import { formatDate, formatNumber, parseNumber, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { niceStep } from './ExerciseGraph';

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

const kg = (value: number) => t('mus.kg', { count: formatNumber(value) });

/** The row of the profile: the latest weight, a tap opens the journal. */
export function BodyWeightRow({ onOpen }: { onOpen: () => void }) {
  const [rows, setRows] = useState<BodyWeight[] | null>(null);
  useEffect(() => {
    let alive = true;
    getBodyWeights()
      .then((data) => alive && setRows(data))
      .catch(() => alive && setRows([]));
    return () => {
      alive = false;
    };
  }, []);
  const last = rows?.[rows.length - 1];
  return (
    <Cell
      icon="scale"
      title={t('weigh.row')}
      value={last ? kg(last.kg) : rows ? t('weigh.none') : undefined}
      onClick={onOpen}
    />
  );
}

function Chart({
  rows,
  picked,
  onPick,
}: {
  rows: BodyWeight[];
  picked: number;
  onPick: (i: number) => void;
}) {
  const values = rows.map((row) => row.kg);
  const from = parse(rows[0].weighed_on);
  const span = Math.max(parse(rows[rows.length - 1].weighed_on) - from, DAY);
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
        (best, row, i) =>
          Math.abs(x(row.weighed_on) - at) < Math.abs(x(rows[best].weighed_on) - at) ? i : best,
        0,
      ),
    );
  };
  const points = rows.map((row) => `${x(row.weighed_on)},${y(row.kg)}`).join(' ');
  return (
    <svg
      className="xg"
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      role="img"
      aria-label={`${t('weigh.chart')}: ${kg(values[0])} → ${kg(values[values.length - 1])}`}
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
        points={`${x(rows[0].weighed_on)},${base} ${points} ${x(rows[rows.length - 1].weighed_on)},${base}`}
      />
      <line
        className="pick"
        x1={x(rows[picked].weighed_on)}
        x2={x(rows[picked].weighed_on)}
        y1={TOP}
        y2={base}
      />
      <g style={{ color: 'var(--accent)' }}>
        <polyline className="line" points={points} />
        {rows.map((row, i) =>
          rows.length <= 40 || i === picked ? (
            <circle
              key={row.id}
              cx={x(row.weighed_on)}
              cy={y(row.kg)}
              r={i === picked ? 5 : 4}
              className={i === picked ? 'on' : undefined}
            />
          ) : null,
        )}
      </g>
      <text x={LEFT} y={HEIGHT - 6} textAnchor="start">
        {formatDate(rows[0].weighed_on)}
      </text>
      <text x={WIDTH - RIGHT} y={HEIGHT - 6} textAnchor="end">
        {formatDate(rows[rows.length - 1].weighed_on)}
      </text>
    </svg>
  );
}

/** The journal of weighings: the last weight, a field to add one, a graph and the list. */
export function BodyWeightScreen() {
  const load = useCallback(() => getBodyWeights(), []);
  const { data: loaded, error, reload } = useLoad(load);
  const [rows, setRows] = useState<BodyWeight[] | null>(null);
  const [text, setText] = useState('');
  const [invalid, setInvalid] = useState(false);
  const [picked, setPicked] = useState<number | undefined>();
  const [failed, setFailed] = useState(false);
  const list = rows ?? loaded;

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!list) return <Skeleton />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const value = parseNumber(text);
    if (value === null || value < 30 || value > 300) {
      setInvalid(true);
      return;
    }
    setInvalid(false);
    setFailed(false);
    try {
      setRows(await addBodyWeight(Math.round(value * 10) / 10, today()));
      setText('');
      setPicked(undefined);
    } catch {
      setFailed(true);
    }
  };

  const remove = async (id: number) => {
    try {
      setRows(await deleteBodyWeight(id));
      setPicked(undefined);
    } catch {
      setFailed(true);
    }
  };

  const at = Math.min(picked ?? list.length - 1, list.length - 1);
  const last = list[list.length - 1];
  const change = list.length > 1 ? last.kg - list[0].kg : null;

  return (
    <div className="stack">
      <h1>{t('weigh.title.page')}</h1>
      <form className="card" onSubmit={(event) => void submit(event)}>
        <p className="xg-value">
          <span>{t('weigh.now')}</span>
          <strong>{last ? kg(last.kg) : '—'}</strong>
        </p>
        <label>
          {t('weigh.kg')}
          <input
            name="weight"
            inputMode="decimal"
            autoComplete="off"
            value={text}
            aria-invalid={invalid}
            onChange={(event) => setText(event.target.value)}
          />
        </label>
        {invalid && (
          <p className="error" role="alert">
            {t('weigh.invalid')}
          </p>
        )}
        {failed && (
          <p className="error" role="alert">
            {t('workout.failed')}
          </p>
        )}
        <button type="submit">{t('weigh.add')}</button>
        <p className="hint">{t('weigh.hint')}</p>
      </form>
      {list.length < 2 ? (
        <p className="hint">{t('weigh.empty')}</p>
      ) : (
        <section className="card">
          <Chart rows={list} picked={at} onPick={setPicked} />
          <p className="xg-value" aria-live="polite">
            <strong>{kg(list[at].kg)}</strong>
            <span>{formatDate(list[at].weighed_on)}</span>
          </p>
          {change !== null && (
            <p className="week-row">
              <small>{t('weigh.change')}</small>
              <small>
                {change > 0 ? '+' : ''}
                {formatNumber(Math.round(change * 10) / 10)} {t('weigh.unit')}
              </small>
            </p>
          )}
        </section>
      )}
      {list.length > 0 && (
        <>
          <h2 className="label">{t('weigh.history')}</h2>
          <ul className="group">
            {[...list].reverse().map((row) => (
              <li key={row.id} className="weigh-row">
                <span>
                  <strong>{kg(row.kg)}</strong>
                  <small>{formatDate(row.weighed_on)}</small>
                </span>
                <button
                  type="button"
                  className="secondary danger"
                  onClick={() => void remove(row.id)}
                >
                  {t('weigh.remove')}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
