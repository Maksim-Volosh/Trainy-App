/** The graph of an exercise without weight: time, distance, pace or repetitions by day. */
import { useState } from 'react';

import type { Exercise } from '../api/client';
import { formatDate, formatDuration, formatNumber, paceText } from '../format';
import { distanceToDisplay } from '../units';
import { t, type TranslationKey } from '../i18n';
import { LineChart, type ChartPoint } from './LineChart';

type History = Exercise['history'][number];
type Metric = 'minutes' | 'km' | 'pace' | 'seconds' | 'reps';

const sum = (values: number[]) => values.reduce((total, value) => total + value, 0);

/** One value of a metric for a day; null when the day has nothing to say for it. */
function valueOf(entry: History, metric: Metric): number | null {
  const sets = entry.sets;
  const timed = sets.filter((set) => set.timed || metric === 'minutes' || metric === 'seconds');
  switch (metric) {
    case 'minutes':
      return sets.length ? sum(sets.map((set) => set.reps)) / 60 : null;
    case 'km': {
      const km = sum(sets.map((set) => set.distance_km ?? 0));
      return km > 0 ? distanceToDisplay(km) : null;
    }
    case 'pace': {
      const km = sum(sets.filter((set) => set.distance_km).map((set) => set.distance_km ?? 0));
      const seconds = sum(sets.filter((set) => set.distance_km).map((set) => set.reps));
      return km > 0 ? seconds / distanceToDisplay(km) / 60 : null; // minutes per shown unit
    }
    case 'seconds':
      return timed.length ? Math.max(...timed.map((set) => set.reps)) : null;
    case 'reps': {
      const counted = sets.filter((set) => !set.timed);
      return counted.length ? sum(counted.map((set) => set.reps)) : null;
    }
  }
}

function metricsOf(kind: Exercise['record_type'], history: History[]): Metric[] {
  if (kind === 'cardio') {
    const far = history.some((entry) => entry.sets.some((set) => set.distance_km));
    return far ? ['minutes', 'km', 'pace'] : ['minutes'];
  }
  if (kind === 'time') return ['seconds'];
  if (kind === 'reps') return ['reps'];
  const timed = history.some((entry) => entry.sets.some((set) => set.timed));
  return timed ? ['reps', 'seconds'] : ['reps'];
}

function format(metric: Metric, value: number): string {
  switch (metric) {
    case 'minutes':
      return formatDuration(Math.round(value * 60));
    case 'km':
      return `${formatNumber(Math.round(value * 100) / 100)} ${t('unit.km')}`;
    case 'pace':
      return paceText(value * 60);
    case 'seconds':
      return formatDuration(Math.round(value));
    case 'reps':
      return t('graph.unitReps', { count: formatNumber(value) });
  }
}

export function ValueGraph({ exercise }: { exercise: Exercise }) {
  const metrics = metricsOf(exercise.record_type, exercise.history);
  const [metric, setMetric] = useState<Metric>(metrics[0]);
  const [picked, setPicked] = useState<number | undefined>();

  // Oldest first, only the days that have something to say for the metric.
  const rows: ChartPoint[] = [...exercise.history].reverse().flatMap((entry, index) => {
    const value = valueOf(entry, metric);
    return value === null ? [] : [{ id: index, day: entry.performed_on, value }];
  });

  return (
    <>
      {metrics.length > 1 && (
        <div className="chips" role="group" aria-label={t('exerciseHistory.tabGraph')}>
          {metrics.map((name) => (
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
              {t(`valueGraph.${name}` as TranslationKey)}
            </button>
          ))}
        </div>
      )}
      {rows.length < 2 ? (
        <p className="hint">{t('valueGraph.few')}</p>
      ) : (
        <section className="card">
          <LineChart
            rows={rows}
            picked={Math.min(picked ?? rows.length - 1, rows.length - 1)}
            onPick={setPicked}
            label={`${t(`valueGraph.${metric}` as TranslationKey)}: ${format(metric, rows[0].value)} → ${format(metric, rows[rows.length - 1].value)}`}
          />
          <p className="xg-value" aria-live="polite">
            <strong>
              {format(metric, rows[Math.min(picked ?? rows.length - 1, rows.length - 1)].value)}
            </strong>
            <span>
              {formatDate(rows[Math.min(picked ?? rows.length - 1, rows.length - 1)].day)}
            </span>
          </p>
        </section>
      )}
    </>
  );
}
