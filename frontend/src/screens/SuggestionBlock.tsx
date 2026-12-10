import { useState } from 'react';

import type { History, Suggestion } from '../api/client';
import { formatDate, formatNumber, formatWeight } from '../format';
import { t, type TranslationKey } from '../i18n';
import { conclusion } from './conclusion';
import { typeMark } from './SetRow';

type Reason = Suggestion['reasons'][number];

export function reasonText(reason: Reason, suggestion: Suggestion): string {
  const params = Object.fromEntries(
    Object.entries(reason.params).map(([key, value]) => [key, formatNumber(Number(value))]),
  );
  return t(`reason.${reason.code}`, {
    low: `${suggestion.reps_low}`,
    high: `${suggestion.reps_high}`,
    ...params,
  });
}

const stepName = (reason: Reason) =>
  reason.code === 'off_range' || reason.code === 'took_weight' ? reason.code : reason.rule;

/** The rules that moved the weight, in the order they did. */
function stepsOf(reasons: Reason[]): Reason[] {
  return reasons
    .filter((reason) => reason.weight !== null && reason.code !== 'injury_warning')
    .filter((reason, index, all) => index === 0 || reason.weight !== all[index - 1].weight);
}

interface Props {
  suggestion: Suggestion;
  /** The latest workouts with the exercise, newest first; shown on request. */
  history?: History[];
  /** Inside a workout the rows below already show the numbers. */
  compact?: boolean;
}

export function SuggestionBlock({ suggestion, history = [], compact }: Props) {
  const [open, setOpen] = useState(false);
  const { weight, previous_weight: previous, reasons } = suggestion;
  const steps = stepsOf(reasons);
  const reps = `${suggestion.reps_low}–${suggestion.reps_high}`;
  // The warning matters even when "why" is closed.
  const warning = reasons.find((reason) => reason.code === 'injury_warning');

  if (weight === null) {
    return (
      <section className={compact ? 'suggestion compact' : 'suggestion'}>
        <p>{conclusion(suggestion)}</p>
      </section>
    );
  }

  return (
    <section className={compact ? 'suggestion compact' : 'suggestion'}>
      {!compact && <small>{t('hint.title')}</small>}
      <strong>
        {formatWeight(weight)} × {reps}
      </strong>
      {!compact && <small>{t('hint.sets', { count: `${suggestion.sets}` })}</small>}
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
      <p>{conclusion(suggestion)}</p>
      {open && (
        <>
          {previous !== null && <p>{t('hint.last', { weight: formatWeight(previous) })}</p>}
          {history.map((workout) => (
            <section key={workout.performed_on} className="past">
              <h3>{formatDate(workout.performed_on)}</h3>
              <ol>
                {workout.sets.map((set, index) => (
                  <li key={index}>
                    <span className="set-type">{typeMark(set.type, index + 1)}</span>
                    <span>
                      {formatWeight(set.weight)} × {set.reps}
                    </span>
                    {set.type !== 'work' && <small>{t(`set.${set.type}`)}</small>}
                  </li>
                ))}
              </ol>
            </section>
          ))}
          {suggestion.scheme === 'pyramid' && <p>{t('hint.pyramid')}</p>}
          {steps.length > 1 &&
            steps.map((step) => (
              <p key={step.code}>
                {t(`step.${stepName(step)}` as TranslationKey)}: {formatWeight(step.weight!)}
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
