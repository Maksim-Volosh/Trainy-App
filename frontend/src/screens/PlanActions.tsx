/** Moving one planned workout to another date, or skipping it. */
import { useState } from 'react';

import { changePlan, type BreakReason, type PlannedWorkout } from '../api/client';
import { formatDate, today } from '../format';
import { t } from '../i18n';

export function PlanActions(props: {
  planned: PlannedWorkout;
  reason?: BreakReason | null;
  /** A missed workout can be done right away. */
  offerToday?: boolean;
  onChanged: (movedTo: string | null) => void;
}) {
  const { planned } = props;
  const [moving, setMoving] = useState(false);
  const [date, setDate] = useState('');
  const [failed, setFailed] = useState(false);

  const save = (movedTo: string | null) => {
    setFailed(false);
    changePlan({
      day_id: planned.day_id,
      original_date: planned.original_date,
      moved_to: movedTo,
      reason: props.reason ?? null,
    }).then(
      () => {
        setMoving(false);
        props.onChanged(movedTo);
      },
      () => setFailed(true),
    );
  };

  return (
    <>
      {planned.on !== planned.original_date && (
        <p className="hint">{t('plan.movedFrom', { date: formatDate(planned.original_date) })}</p>
      )}
      {props.offerToday && (
        <button type="button" onClick={() => save(today())}>
          {t('plan.today')}
        </button>
      )}
      <div className="row">
        <button
          type="button"
          className="secondary"
          aria-expanded={moving}
          onClick={() => setMoving(!moving)}
        >
          {t('plan.move')}
        </button>
        <button type="button" className="secondary" onClick={() => save(null)}>
          {t('plan.skip')}
        </button>
      </div>
      {moving && (
        <>
          <label>
            {t('plan.date')}
            <input
              type="date"
              min={today()}
              value={date}
              onChange={(event) => setDate(event.target.value)}
            />
          </label>
          <button type="button" disabled={date < today()} onClick={() => save(date)}>
            {t('plan.moveHere')}
          </button>
        </>
      )}
      {failed && <p className="error">{t('notSaved')}</p>}
    </>
  );
}
