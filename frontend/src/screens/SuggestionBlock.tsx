import { useState } from 'react';

import type { Suggestion } from '../api/client';
import { formatNumber, formatWeight } from '../format';
import { t } from '../i18n';

type Reason = Suggestion['reasons'][number];

function reasonText(reason: Reason, suggestion: Suggestion): string {
  const params = Object.fromEntries(
    Object.entries(reason.params).map(([key, value]) => [key, formatNumber(Number(value))]),
  );
  return t(`reason.${reason.code}`, {
    low: `${suggestion.reps_low}`,
    high: `${suggestion.reps_high}`,
    ...params,
  });
}

export function SuggestionBlock({ suggestion }: { suggestion: Suggestion }) {
  const [open, setOpen] = useState(false);
  const { weight, previous_weight: previous, reasons } = suggestion;
  const reps = `${suggestion.reps_low}–${suggestion.reps_high}`;
  // The warning matters even when "why" is closed; otherwise show the deciding reason.
  const warning = reasons.find((reason) => reason.code === 'injury_warning');
  const main = reasons.filter((reason) => reason !== warning).at(-1)!;

  if (weight === null) {
    return (
      <section className="suggestion">
        <p>{reasonText(main, suggestion)}</p>
      </section>
    );
  }

  return (
    <section className="suggestion">
      <small>{t('hint.title')}</small>
      <strong>
        {formatWeight(weight)} × {reps}
      </strong>
      <small>{t('hint.sets', { count: `${suggestion.sets}` })}</small>
      {suggestion.lead_ins.length > 0 && (
        <p>
          {t('hint.leadIns', {
            sets: suggestion.lead_ins
              .map((set) => `${formatNumber(set.weight)}×${set.reps}`)
              .join(', '),
          })}
        </p>
      )}
      {warning && <p className="error">{reasonText(warning, suggestion)}</p>}
      {!open && <p>{reasonText(main, suggestion)}</p>}
      {open && (
        <>
          {previous !== null && <p>{t('hint.last', { weight: formatWeight(previous) })}</p>}
          {suggestion.scheme === 'pyramid' && <p>{t('hint.pyramid')}</p>}
          {reasons.map((reason) => (
            <p key={reason.code}>
              {reasonText(reason, suggestion)}
              {reason.weight !== null && ` → ${formatWeight(reason.weight)}`}
            </p>
          ))}
        </>
      )}
      <button
        type="button"
        className="secondary"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        {t('hint.why')}
      </button>
    </section>
  );
}
