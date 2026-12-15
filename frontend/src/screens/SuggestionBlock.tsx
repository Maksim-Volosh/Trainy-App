import { useState } from 'react';

import type { History, Suggestion } from '../api/client';
import { formatDate, formatWeight, paramText, weightText } from '../format';
import { t } from '../i18n';
import { conclusion } from './conclusion';
import { typeMark } from './SetRow';

type Reason = Suggestion['reasons'][number];

export function reasonText(reason: Reason, suggestion: Suggestion): string {
  const params = Object.fromEntries(
    Object.entries(reason.params).map(([key, value]) => [
      key,
      key === 'day' ? formatDate(value) : paramText(key, value),
    ]),
  );
  // What became of the usual weight is said together with it.
  let code: Parameters<typeof t>[0] = `reason.${reason.code}`;
  const usual = Number(reason.params.usual);
  if (reason.code === 'off_range' && suggestion.weight !== null && suggestion.weight !== usual) {
    code = suggestion.weight < usual ? 'reason.off_range_rest' : 'reason.off_range_more';
  }
  return t(code, {
    low: `${suggestion.reps_low}`,
    high: `${suggestion.reps_high}`,
    weight: suggestion.weight === null ? '' : formatWeight(suggestion.weight),
    ...params,
  });
}

/** The workouts the advice rests on, usually only the latest one. */
function basis(reasons: Reason[], history: History[]): History[] {
  if (reasons.some((r) => r.code === 'missed_twice')) return history.slice(0, 2);
  // The usual weight may have been done earlier than the latest workout; the day is named
  // when the rule knows it.
  const rule = reasons.find((r) => ['off_range', 'proven', 'secure_first'].includes(r.code));
  const usual = Number(rule?.params.usual);
  const source =
    history.find((w) => w.performed_on === rule?.params.day) ??
    history.find((w) => w.sets.some((s) => s.weight === usual));
  return history.filter((w, index) => index === 0 || w === source);
}

interface Props {
  suggestion: Suggestion;
  /** The latest workouts with the exercise, newest first. */
  history?: History[];
  /** Inside a workout the rows below already show the numbers. */
  compact?: boolean;
}

export function SuggestionBlock({ suggestion, history = [], compact }: Props) {
  const [open, setOpen] = useState(false);
  const { weight, reasons } = suggestion;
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

  // Inside a workout it is a link in the line: the button that records must stay on screen.
  const why = (
    <button
      type="button"
      data-coach="why"
      className={compact ? 'link inline' : 'secondary'}
      aria-expanded={open}
      onClick={() => setOpen(!open)}
    >
      {t('hint.why')}
    </button>
  );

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
              .map((set) => `${weightText(set.weight)}×${set.reps}`)
              .join(', '),
          })}
        </p>
      )}
      {warning && <p className="error">{reasonText(warning, suggestion)}</p>}
      <p>
        {conclusion(suggestion)}
        {compact && <> {why}</>}
      </p>
      {suggestion.next_weight != null && (
        <p className="next">{t('hint.next', { weight: formatWeight(suggestion.next_weight) })}</p>
      )}
      {open && (
        <>
          {/* Without a past workout the list is empty: the words say where the weight comes from. */}
          {basis(reasons, history).length === 0 && (
            <p>
              {t(
                reasons.some((r) => r.code === 'first_time_light')
                  ? 'hint.whyFirst'
                  : 'hint.whyNoHistory',
              )}
            </p>
          )}
          {basis(reasons, history).map((workout) => (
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
        </>
      )}
      {!compact && why}
    </section>
  );
}
