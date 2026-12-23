/** A month at a glance: what was done, what is planned; below it the chosen day. */
import { useCallback, useState } from 'react';

import { getHistory, getPlan, type HistoryItem, type PlannedWorkout } from '../api/client';
import { Cup, LoadError, Skeleton } from '../components';
import { formatDate, today } from '../format';
import { locale, t } from '../i18n';
import { useLoad } from '../useLoad';
import { PlanActions } from './PlanActions';
import { Icon } from '../icons';
import { ShareButton } from '../ShareButton';

const WEEKDAYS = [1, 2, 3, 4, 5, 6, 7] as const;
const monthFormat = new Intl.DateTimeFormat(locale(), { month: 'long', year: 'numeric' });
const dayLabel = new Intl.DateTimeFormat(locale(), { day: 'numeric', month: 'long' });

const toDay = (date: Date) => {
  const two = (value: number) => `${value}`.padStart(2, '0');
  return `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`;
};
const fromDay = (day: string) => {
  const [year, month, date] = day.split('-').map(Number);
  return new Date(year, month - 1, date);
};

function title(item: HistoryItem): string {
  if (item.day_name) return item.day_name;
  return t(item.source === 'import' ? 'history.import' : 'history.free');
}

function WorkoutRow({ item, onOpen }: { item: HistoryItem; onOpen: (id: number) => void }) {
  return (
    <button type="button" className="cell history-row" onClick={() => onOpen(item.id)}>
      <span className="history-head">
        <strong>{title(item)}</strong>
        <span className="cups">
          {item.gold > 0 && (
            <>
              <Cup color="gold" /> {item.gold}
            </>
          )}
          {item.blue > 0 && (
            <>
              <Cup color="blue" /> {item.blue}
            </>
          )}
        </span>
      </span>
      <small>
        {[
          ...(item.minutes === null ? [] : [t('history.minutes', { count: `${item.minutes}` })]),
          t('history.sets', { count: `${item.sets}` }),
          ...(item.light_week ? [t('lightWeek.mark')] : []),
        ].join(' · ')}
      </small>
      <small>{item.exercises.join(', ')}</small>
    </button>
  );
}

/** Past workouts under the calendar come this many at a time. */
const PAGE = 10;

export function CalendarScreen(props: { version: number; onOpen: (id: number) => void }) {
  const { version, onOpen } = props;
  // A chosen day shows only itself; without one the past workouts are listed.
  const [selected, setSelected] = useState<string | null>(null);
  const [shown, setShown] = useState(PAGE);
  // The first day of the month on screen.
  const [month, setMonth] = useState(() => `${today().slice(0, 7)}-01`);
  const [changed, setChanged] = useState(0);

  const loadHistory = useCallback(() => {
    void version;
    return getHistory();
  }, [version]);
  const history = useLoad(loadHistory);

  const first = fromDay(month);
  const last = toDay(new Date(first.getFullYear(), first.getMonth() + 1, 0));
  const loadPlan = useCallback(() => {
    void version;
    void changed;
    // Only the future is planned; a miss is asked about on the first screen.
    const from = month > today() ? month : today();
    return from > last ? Promise.resolve([]) : getPlan(from, last);
  }, [month, last, version, changed]);
  const plan = useLoad<PlannedWorkout[]>(loadPlan);

  if (history.error !== undefined) return <LoadError onRetry={history.reload} />;
  if (!history.data) return <Skeleton />;

  const done = history.data;
  const planned = (plan.data ?? []).filter(
    (item) => !done.some((w) => w.performed_on === item.on && w.day_name === item.day_name),
  );
  const length = fromDay(last).getDate();
  const offset = (first.getDay() + 6) % 7; // Monday first
  const shift = (months: number) =>
    setMonth(toDay(new Date(first.getFullYear(), first.getMonth() + months, 1)));
  const onSelected = done.filter((item) => item.performed_on === selected);
  const plannedSelected = planned.filter((item) => item.on === selected);
  const inMonth = done.filter((item) => item.performed_on.startsWith(month.slice(0, 7)));
  const minutes = inMonth.reduce((sum, item) => sum + (item.minutes ?? 0), 0);
  const cups = inMonth.reduce((sum, item) => sum + item.gold + item.blue, 0);
  const past = [...done].sort((a, b) => b.performed_on.localeCompare(a.performed_on));

  return (
    <>
      <div className="month-head">
        <button
          type="button"
          className="secondary"
          aria-label={t('calendar.previous')}
          onClick={() => shift(-1)}
        >
          <Icon name="chevronLeft" />
        </button>
        <strong>{monthFormat.format(first).replace(/\sг\.$/, '')}</strong>
        <button
          type="button"
          className="secondary"
          aria-label={t('calendar.next')}
          onClick={() => shift(1)}
        >
          <Icon name="chevronRight" />
        </button>
      </div>
      <div className="month" data-coach="month">
        {WEEKDAYS.map((weekday) => (
          <small key={weekday}>{t(`weekday.${weekday}`)}</small>
        ))}
        {Array.from({ length: offset }, (_, index) => (
          <span key={`empty-${index}`} />
        ))}
        {Array.from({ length }, (_, index) => {
          const day = `${month.slice(0, 8)}${`${index + 1}`.padStart(2, '0')}`;
          const isDone = done.some((item) => item.performed_on === day);
          const isPlanned = planned.some((item) => item.on === day);
          return (
            <button
              key={day}
              type="button"
              className={[
                'date',
                isDone && 'done',
                isPlanned && 'planned',
                day === today() && 'now',
              ]
                .filter(Boolean)
                .join(' ')}
              aria-label={[
                dayLabel.format(fromDay(day)),
                ...(isDone ? [t('calendar.done')] : []),
                ...(isPlanned ? [t('calendar.planned')] : []),
              ].join(', ')}
              aria-pressed={day === selected}
              onClick={() => setSelected(day === selected ? null : day)}
            >
              {index + 1}
            </button>
          );
        })}
      </div>
      {inMonth.length > 0 && (
        <ShareButton
          card={{
            kind: 'period',
            label: t('share.month'),
            heading: '',
            title: monthFormat.format(first).replace(/\sг\.$/, ''),
            stats: [
              [`${inMonth.length}`, t('share.workouts')],
              ...(minutes > 0 ? [[`${minutes}`, t('done.minutes')] as [string, string]] : []),
              [`${inMonth.reduce((sum, item) => sum + item.sets, 0)}`, t('done.sets')],
              ...(cups > 0 ? [[`${cups}`, t('share.records')] as [string, string]] : []),
            ],
            rows: [],
          }}
        />
      )}

      {selected === null ? (
        <>
          <h2 className="label">{t('calendar.past')}</h2>
          <ul className="group" hidden={!past.length}>
            {past.slice(0, shown).map((item) => (
              <li key={item.id}>
                <WorkoutRow item={item} onOpen={onOpen} />
              </li>
            ))}
          </ul>
          {past.length > shown && (
            <button type="button" className="secondary" onClick={() => setShown(shown + PAGE)}>
              {t('calendar.more')}
            </button>
          )}
          {!past.length && <p className="hint">{t('history.empty')}</p>}
        </>
      ) : (
        <>
          <h2>{formatDate(selected)}</h2>
          {plannedSelected.map((item) => (
            <section className="card" key={`${item.day_id}-${item.original_date}`}>
              <p>
                <strong>{item.day_name}</strong> · {t('calendar.planned')}
              </p>
              <PlanActions planned={item} onChanged={() => setChanged((value) => value + 1)} />
            </section>
          ))}
          <ul className="group" hidden={!onSelected.length}>
            {onSelected.map((item) => (
              <li key={item.id}>
                <WorkoutRow item={item} onOpen={onOpen} />
              </li>
            ))}
          </ul>
          {!onSelected.length && !plannedSelected.length && (
            <p className="hint">{t('calendar.nothing')}</p>
          )}
          <button type="button" className="link" onClick={() => setSelected(null)}>
            {t('calendar.all')}
          </button>
        </>
      )}
    </>
  );
}
