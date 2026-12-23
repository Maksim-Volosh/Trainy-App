/** The normal or the light week: the button that says which one it is, and the choice. */
import { useState } from 'react';

import { chooseLightWeek, type LightWeek, type LightWeekChoice } from '../api/client';
import { Cell, Sheet } from '../components';
import { formatDate, today } from '../format';
import { t } from '../i18n';
import { ArticleLink } from '../knowledge/ArticleLink';

const DAY = 24 * 60 * 60 * 1000;

/** The day after some days, as YYYY-MM-DD. */
function shifted(day: string, days: number): string {
  return new Date(Date.parse(day) + days * DAY).toISOString().slice(0, 10);
}

/** The Monday after the day and the Sunday that closes its week. */
export function weekEdges(day: string): { sunday: string; monday: string } {
  const past = (new Date(Date.parse(day)).getUTCDay() + 6) % 7;
  return { sunday: shifted(day, 6 - past), monday: shifted(day, 7 - past) };
}

function name(week: LightWeek): string {
  if (week.on) return t('lightWeek.on');
  return t(week.planned_from ? 'lightWeek.planned' : 'lightWeek.normal');
}

/** Sends the answer; true while it is on its way. */
function useChoice(onChanged: () => void) {
  const [state, setState] = useState<'idle' | 'busy' | 'failed'>('idle');
  const choose = (choice: LightWeekChoice, then?: () => void) => {
    setState('busy');
    chooseLightWeek(choice, today()).then(
      () => {
        setState('idle');
        then?.();
        onChanged();
      },
      () => setState('failed'),
    );
  };
  return { choose, busy: state === 'busy', failed: state === 'failed' };
}

/** The button with the week of now: a chip under the title, or a row in a group. */
export function WeekButton(props: { week: LightWeek; row?: boolean; onChanged: () => void }) {
  const { week } = props;
  const [open, setOpen] = useState(false);
  const { choose, busy, failed } = useChoice(props.onChanged);
  const { sunday, monday } = weekEdges(today());
  const option = (choice: LightWeekChoice, title: string, hint: string) => (
    <button
      type="button"
      className="choice"
      disabled={busy}
      onClick={() => choose(choice, () => setOpen(false))}
    >
      <strong>{title}</strong>
      <small>{hint}</small>
    </button>
  );
  return (
    <>
      {props.row ? (
        <Cell title={name(week)} onClick={() => setOpen(true)} />
      ) : (
        <button
          type="button"
          className={week.on ? 'chip light-week' : 'chip'}
          aria-haspopup="dialog"
          onClick={() => setOpen(true)}
        >
          {name(week)}
        </button>
      )}
      {open && (
        <Sheet title={t('lightWeek.title')} onClose={() => setOpen(false)}>
          <p>{t('lightWeek.about')}</p>
          {week.on ? (
            option('off', t('lightWeek.end'), t('lightWeek.endHint'))
          ) : (
            <>
              {option(
                'this_week',
                t('lightWeek.today'),
                t('lightWeek.until', { day: formatDate(sunday) }),
              )}
              {week.planned_from
                ? option('off', t('lightWeek.cancel'), t('lightWeek.cancelHint'))
                : option(
                    'next_week',
                    t('lightWeek.monday'),
                    t('lightWeek.span', {
                      from: formatDate(monday),
                      to: formatDate(shifted(monday, 6)),
                    }),
                  )}
            </>
          )}
          {failed && <p className="error">{t('notSaved')}</p>}
          <ArticleLink id="periodization" />
        </Sheet>
      )}
    </>
  );
}

/** After weeks without a break the light one is suggested; the person decides. */
export function LightWeekOffer({ onChanged }: { onChanged: () => void }) {
  const { choose, busy, failed } = useChoice(onChanged);
  return (
    <div className="card">
      <h2>{t('lightWeek.offerTitle')}</h2>
      <p>{t('lightWeek.offer')}</p>
      {failed && <p className="error">{t('notSaved')}</p>}
      <button
        type="button"
        className="choice primary"
        disabled={busy}
        onClick={() => choose('next_week')}
      >
        <strong>{t('lightWeek.offerYes')}</strong>
      </button>
      <button type="button" className="choice" disabled={busy} onClick={() => choose('later')}>
        <strong>{t('lightWeek.offerNo')}</strong>
      </button>
    </div>
  );
}
