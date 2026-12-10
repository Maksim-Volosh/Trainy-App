import { t } from './i18n';

export function Skeleton() {
  return (
    <div className="stack" aria-busy="true" aria-label={t('loading')}>
      <div className="skeleton skeleton-title" />
      <div className="skeleton" />
      <div className="skeleton" />
    </div>
  );
}

export function LoadError({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="stack">
      <h2>{t('error.title')}</h2>
      <p className="hint">{t('error.text')}</p>
      <button type="button" onClick={onRetry}>
        {t('error.retry')}
      </button>
    </div>
  );
}

export function Cup({ color }: { color: 'gold' | 'blue' }) {
  return (
    <svg
      className={`cup cup-${color}`}
      viewBox="0 0 24 24"
      role="img"
      aria-label={t(`record.${color}`)}
    >
      <path d="M7 3h10v2h3v3a4 4 0 0 1-3.6 4A5 5 0 0 1 13 14.9V18h3v3H8v-3h3v-3.1A5 5 0 0 1 7.600 12 4 4 0 0 1 4 8V5h3V3Zm0 4H6v1a2 2 0 0 0 1 1.700V7Zm10 0v2.700A2 2 0 0 0 18 8V7h-1Z" />
    </svg>
  );
}

interface ChipsProps<T> {
  values: readonly T[];
  selected: T | null;
  label: (value: T) => string;
  onSelect: (value: T) => void;
  name: string;
}

/** One choice out of a few, shown at once. */
export function Chips<T extends string | number>(props: ChipsProps<T>) {
  return (
    <div className="chips" role="group" aria-label={props.name}>
      {props.values.map((value) => (
        <button
          key={value}
          type="button"
          className="chip"
          aria-pressed={props.selected === value}
          onClick={() => props.onSelect(value)}
        >
          {props.label(value)}
        </button>
      ))}
    </div>
  );
}
