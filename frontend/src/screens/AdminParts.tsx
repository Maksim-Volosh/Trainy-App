import type { ReactNode } from 'react';

import { formatNumber } from '../format';

/** One number with a caption: the cells of the owner's overview. */
export function Stat({
  value,
  caption,
  note,
}: {
  value: ReactNode;
  caption: string;
  note?: string;
}) {
  return (
    <div className="admin-stat">
      <b>{value}</b>
      <span>{caption}</span>
      {note && <small className="hint">{note}</small>}
    </div>
  );
}

export function StatGrid({ children }: { children: ReactNode }) {
  return <div className="admin-grid">{children}</div>;
}

export function Block({
  title,
  hint,
  children,
}: {
  title: string;
  hint?: string;
  children: ReactNode;
}) {
  return (
    <section className="card">
      <h2>{title}</h2>
      {hint && <small className="hint">{hint}</small>}
      {children}
    </section>
  );
}

/** Rows with a bar behind the number; the longest one fills the line. */
export function Bars({
  rows,
  empty = 'Пока пусто.',
  format = (value: number) => `${value}`,
}: {
  rows: { key: string; label: string; value: number }[];
  empty?: string;
  format?: (value: number) => string;
}) {
  if (rows.length === 0) return <p className="hint">{empty}</p>;
  const top = Math.max(...rows.map((row) => row.value), 1);
  return (
    <ul className="admin-bars">
      {rows.map((row) => (
        <li key={row.key}>
          <span className="admin-bar-label">{row.label}</span>
          <span className="admin-bar-track">
            <i style={{ width: `${(row.value / top) * 100}%` }} />
          </span>
          <b>{format(row.value)}</b>
        </li>
      ))}
    </ul>
  );
}

/** Vertical columns, one per week; the last one is the week going on. */
export function Columns({ values, labels }: { values: number[]; labels: string[] }) {
  const top = Math.max(...values, 1);
  return (
    <div className="admin-columns" role="img" aria-label={values.join(', ')}>
      {values.map((value, i) => (
        <div key={labels[i]}>
          <b>{value || ''}</b>
          <i style={{ height: `${Math.max((value / top) * 100, value ? 4 : 0)}%` }} />
          <small>{labels[i]}</small>
        </div>
      ))}
    </div>
  );
}

export const minutes = (value: number | null | undefined) =>
  value == null ? '—' : `${formatNumber(Math.round(value))} мин`;
