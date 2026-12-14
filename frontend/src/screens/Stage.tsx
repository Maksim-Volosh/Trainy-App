/** The likely reasons of standing still, and what was lifted before the last long pause. */
import type { Reason } from '../api/client';
import { formatDate, formatNumber, formatWeight } from '../format';
import { t } from '../i18n';

export function reasonText({ code, count, total, value, muscle, day, since }: Reason): string {
  const values = {
    count: `${count ?? ''}`,
    total: `${total ?? ''}`,
    value: value === null ? '' : formatNumber(value),
    muscle: muscle ? t(`muscle.${muscle}`) : '',
    date: day ? formatDate(day) : '',
    since: since ? formatDate(since) : '',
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
