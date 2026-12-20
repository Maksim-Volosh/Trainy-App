import { useEffect, useRef, type CSSProperties, type ReactNode } from 'react';

import { t } from './i18n';
import { Icon, type IconName } from './icons';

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

export function Cup({ color }: { color: 'gold' | 'blue' | 'form' }) {
  if (color === 'form') {
    // Not a record: the form is back after a break.
    return (
      <svg className="cup cup-form" viewBox="0 0 24 24" role="img" aria-label={t('record.form')}>
        <path d="M9.500 16.200 5.300 12l-1.400 1.400 5.600 5.600L20.100 8.400 18.700 7z" />
      </svg>
    );
  }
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
  /** `stack`: one under another, wide; a number: that many equal columns. */
  layout?: 'stack' | number;
}

/** One choice out of a few, shown at once. */
export function Chips<T extends string | number>(props: ChipsProps<T>) {
  return (
    <div
      className={`chips${props.layout === 'stack' ? ' stack' : props.layout ? ' even' : ''}`}
      style={
        typeof props.layout === 'number' ? ({ '--cols': props.layout } as CSSProperties) : undefined
      }
      role="group"
      aria-label={props.name}
    >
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

const TAB_ICONS = {
  today: 'M4 11 12 4l8 7v9h-5v-6H9v6H4Z',
  programs: 'M5 4h14v16H5Zm3 4h8M8 12h8M8 16h5',
  progress: 'M4 18 9.5 11.5l4 3L20 7M15 7h5v5',
  profile: 'M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM5 20c1-4 4-5 7-5s6 1 7 5',
};

export function TabIcon({ tab }: { tab: keyof typeof TAB_ICONS }) {
  return (
    <svg className="tab-icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d={TAB_ICONS[tab]} />
    </svg>
  );
}

interface CellProps {
  title: ReactNode;
  /** A second line under the title. */
  sub?: ReactNode;
  /** Said on the right, before the arrow. */
  value?: ReactNode;
  onClick: () => void;
  coach?: string;
  disabled?: boolean;
  /** A small tile with a line icon before the title. */
  icon?: IconName;
}

/** A row of a group (`.group`): it opens a screen or a panel. */
export function Cell(props: CellProps) {
  return (
    <button
      type="button"
      className="cell"
      data-coach={props.coach}
      disabled={props.disabled}
      onClick={props.onClick}
    >
      {props.icon && (
        <span className="cell-icon">
          <Icon name={props.icon} />
        </span>
      )}
      <span className="cell-main">
        <span>{props.title}</span>
        {props.sub && <small>{props.sub}</small>}
      </span>
      {props.value && <span className="cell-value">{props.value}</span>}
      <span className="chevron">
        <Icon name="chevronRight" />
      </span>
    </button>
  );
}

/** A panel from the bottom: choices that would otherwise crowd the screen. */
export function Sheet(props: { title: string; onClose: () => void; children: ReactNode }) {
  const panel = useRef<HTMLDivElement>(null);
  const close = useRef(props.onClose);
  useEffect(() => {
    close.current = props.onClose;
  });
  useEffect(() => {
    // The panel takes the focus and gives it back; Escape closes it.
    const before = document.activeElement as HTMLElement | null;
    panel.current?.focus({ preventScroll: true });
    const onKey = (event: KeyboardEvent) => event.key === 'Escape' && close.current();
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
      before?.focus?.({ preventScroll: true });
    };
  }, []);
  return (
    <div
      className="backdrop"
      onClick={(event) => event.target === event.currentTarget && props.onClose()}
    >
      <div
        className="sheet"
        role="dialog"
        aria-modal="true"
        aria-label={props.title}
        ref={panel}
        tabIndex={-1}
      >
        <span className="sheet-grip" aria-hidden="true" />
        <div className="sheet-head">
          <h2>{props.title}</h2>
          <button type="button" className="icon" aria-label={t('close')} onClick={props.onClose}>
            <Icon name="close" />
          </button>
        </div>
        {props.children}
      </div>
    </div>
  );
}
