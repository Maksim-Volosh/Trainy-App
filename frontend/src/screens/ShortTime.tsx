/** "How much time is there?": the day cut to fit, shown before anything is started. */
import { type TodayDay } from '../api/client';
import { Chips, Sheet } from '../components';
import { formatClock } from '../format';
import { t } from '../i18n';

const CHOICES = [30, 40, 45, 60];
// Stands for "as long as it takes" among the chips.
const ALL = 0;

/** The choice made in advance: the answer of the questionnaire, if it is among the chips. */
export const usualBudget = (day: TodayDay) =>
  day.usual_minutes !== null && CHOICES.includes(day.usual_minutes) ? day.usual_minutes : null;

function changeLines(plan: NonNullable<TodayDay['plan']>): string[] {
  const lines: string[] = [];
  const rests = new Set<number>();
  for (const change of plan.changes) {
    if (change.kind === 'warmup') lines.push(t('short.warmup'));
    if (change.kind === 'rest') rests.add(change.after!);
  }
  if (rests.size > 0) {
    const times = [...rests].sort((a, b) => b - a).map(formatClock);
    lines.push(t('short.rest', { times: times.join(t('short.and')) }));
  }
  for (const { kind, name, before, after } of plan.changes) {
    if (kind === 'sets')
      lines.push(t('short.sets', { name: name!, after: `${after}`, before: `${before}` }));
    if (kind === 'removed') lines.push(t('short.removed', { name: name! }));
    if (kind === 'superset') lines.push(t('short.superset', { names: name! }));
  }
  return lines;
}

export function ShortTimeSheet(props: {
  day: TodayDay;
  budget: number | null;
  busy: boolean;
  onBudget: (minutes: number | null) => void;
  onStart: () => void;
  onClose: () => void;
}) {
  const { day, budget } = props;
  // The answer for the previous choice stays on screen until the new one arrives.
  const plan = day.plan?.budget === budget ? day.plan : null;
  const ready = budget === null || plan !== null;
  const lines = plan ? changeLines(plan) : [];
  const total = `${plan ? plan.minutes_estimate : day.minutes}`;
  return (
    <Sheet title={t('short.title')} onClose={props.onClose}>
      <Chips
        name={t('short.title')}
        values={[...CHOICES, ALL]}
        selected={budget ?? ALL}
        label={(value) =>
          value === ALL ? t('short.all') : t('profile.minutesValue', { count: `${value}` })
        }
        onSelect={(value) => props.onBudget(value === ALL ? null : value)}
      />
      {ready && (
        <div aria-live="polite">
          {lines.length === 0 && <p>{t('short.fits')}</p>}
          {lines.map((line) => (
            <p key={line}>{line}</p>
          ))}
          {plan && !plan.fits ? (
            <p className="error">{t('short.tooLittle', { count: total })}</p>
          ) : (
            <p>
              <strong>{t('short.total', { count: total })}</strong>
            </p>
          )}
        </div>
      )}
      <p className="hint">{t('short.explain')}</p>
      <button type="button" disabled={props.busy || !ready} onClick={props.onStart}>
        {ready ? t('short.start', { count: total }) : t('today.start')}
      </button>
      <button
        type="button"
        className="secondary"
        onClick={() => {
          props.onBudget(null);
          props.onClose();
        }}
      >
        {t('short.cancel')}
      </button>
    </Sheet>
  );
}
