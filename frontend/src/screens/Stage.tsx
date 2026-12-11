/** The current stage against the whole history, and the likely reasons of standing still. */
import type { Reason, Scope } from '../api/client';
import { formatDate, formatNumber, formatWeight } from '../format';
import { t } from '../i18n';

interface SwitchProps {
  start: string;
  scope: Scope;
  onChange: (scope: Scope) => void;
}

export function ScopeSwitch({ start, scope, onChange }: SwitchProps) {
  const scopes = [
    ['stage', t('scope.stage', { date: formatDate(start) })],
    ['all', t('scope.all')],
  ] as const;
  return (
    <div className="seg two" role="group" aria-label={t('scope.label')}>
      <i aria-hidden="true" style={{ transform: `translateX(${scope === 'all' ? 100 : 0}%)` }} />
      {scopes.map(([name, label]) => (
        <button
          key={name}
          type="button"
          aria-pressed={scope === name}
          onClick={() => onChange(name)}
        >
          {label}
        </button>
      ))}
    </div>
  );
}

function reasonText({ code, count, total, value, muscle, day }: Reason): string {
  const values = {
    count: `${count ?? ''}`,
    total: `${total ?? ''}`,
    value: value === null ? '' : formatNumber(value),
    muscle: muscle ? t(`muscle.${muscle}`) : '',
    date: day ? formatDate(day) : '',
  };
  return t(`reason.${code}`, values).replaceAll('..', '.');
}

export function Reasons({ reasons }: { reasons: Reason[] }) {
  if (!reasons.length) return null;
  return (
    <details className="card">
      <summary>{t('reason.title')}</summary>
      <ol className="reasons">
        {reasons.map((reason) => (
          <li key={reason.code}>{reasonText(reason)}</li>
        ))}
      </ol>
      <p className="hint">{t('reason.unseen')}</p>
    </details>
  );
}

export function priorText(prior: { weight: number; reps: number; regained: boolean }): string {
  const set = `${formatWeight(prior.weight)} × ${prior.reps}`;
  return t(prior.regained ? 'prior.regained' : 'prior.not', { set });
}
