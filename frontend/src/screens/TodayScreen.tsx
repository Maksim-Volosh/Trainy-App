import { useCallback, useState } from 'react';

import { getToday, startWorkout, type BreakReason, type Today, type TodayDay } from '../api/client';
import { Chips, LoadError, Skeleton } from '../components';
import { formatDate, formatNumber, formatTime, formatWeight, today } from '../format';
import { options, t } from '../i18n';
import { useLoad } from '../useLoad';
import { MuscleBars } from './MuscleBars';
import { PlanActions } from './PlanActions';
import { reasonText } from './SuggestionBlock';

interface Props {
  name: string;
  version: number;
  onWorkout: (id: number) => void;
  onOpenExercise: (id: number) => void;
  onPrograms: () => void;
}

function DayList({ day, onOpen }: { day: TodayDay; onOpen: (id: number) => void }) {
  return (
    <ul className="list stack">
      {day.exercises.map((row) => {
        const { suggestion } = row;
        const warning = suggestion.reasons.find((r) => r.code === 'injury_warning');
        const main = suggestion.reasons.filter((r) => r !== warning).at(-1);
        return (
          <li key={row.exercise_id}>
            <button
              type="button"
              data-coach="today-row"
              className="card today-row"
              onClick={() => onOpen(row.exercise_id)}
            >
              <span>{row.name}</span>
              <strong>
                {suggestion.weight === null
                  ? t('today.firstTime')
                  : t('today.target', {
                      weight: formatWeight(suggestion.weight),
                      reps: `${suggestion.reps_low}–${suggestion.reps_high}`,
                      sets: formatNumber(suggestion.sets),
                    })}
              </strong>
              {suggestion.weight !== null && main && <small>{reasonText(main, suggestion)}</small>}
              {warning && <small className="error">{reasonText(warning, suggestion)}</small>}
              <span className="badges">
                {row.record_close && <em>{t('badge.record')}</em>}
                {suggestion.flags.includes('after_break') && <em>{t('badge.break')}</em>}
                {row.plateau && <em>{t('badge.plateau')}</em>}
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

export function TodayScreen({ name, version, onWorkout, onOpenExercise, onPrograms }: Props) {
  const [dayId, setDayId] = useState<number | null>(null);
  const [reason, setReason] = useState<BreakReason | null>(null);
  const [skipped, setSkipped] = useState(false);
  const [choosing, setChoosing] = useState(false);
  const [status, setStatus] = useState<'idle' | 'starting' | 'failed'>('idle');

  const load = useCallback(() => {
    void version;
    return getToday(today(), dayId, reason);
  }, [version, dayId, reason]);
  const { data, error, reload } = useLoad<Today>(load);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;

  const start = (id: number | null) => {
    setStatus('starting');
    startWorkout(today(), id, reason).then(
      (workout) => {
        setStatus('idle');
        setDayId(null);
        setReason(null);
        setSkipped(false);
        onWorkout(workout.id);
      },
      () => setStatus('failed'),
    );
  };
  const busy = status === 'starting';
  const { active, day } = data;
  const away = data.last_workout
    ? Math.round((Date.parse(today()) - Date.parse(data.last_workout)) / 86_400_000)
    : 0;
  const breakAsk = t('today.breakAsk', { days: `${away}` });

  return (
    <>
      <p className="hint">{t('home.greeting', { name })}</p>
      {active ? (
        <button type="button" onClick={() => onWorkout(active.id)}>
          {t('today.continue', { time: formatTime(active.started_at) })}
        </button>
      ) : (
        <>
          {day ? (
            <>
              <div>
                <h1>{day.name}</h1>
                <p className="hint">
                  {[
                    t('today.dayOf', { number: `${day.number}`, total: `${day.total}` }),
                    t('today.minutes', { count: `${day.minutes}` }),
                    ...(data.last_workout
                      ? [t('today.last', { date: formatDate(data.last_workout) })]
                      : []),
                  ].join(' · ')}
                </p>
              </div>
              {data.missed && (
                <div className="card">
                  <p>
                    {t('today.missed', {
                      name: data.missed.day_name,
                      date: formatDate(data.missed.on),
                    })}
                  </p>
                  <p className="hint">{t('today.missedHint')}</p>
                  <Chips
                    name={t('today.missedHint')}
                    values={options<BreakReason>('breakReason')}
                    selected={reason}
                    label={(value) => t(`breakReason.${value}`)}
                    onSelect={setReason}
                  />
                  <PlanActions
                    planned={data.missed}
                    reason={reason}
                    offerToday
                    onChanged={reload}
                  />
                </div>
              )}
              {day.ask_break_reason && !skipped && (
                <div className="card">
                  <p>{breakAsk}</p>
                  <p className="hint">{t('today.breakHint')}</p>
                  <Chips
                    name={breakAsk}
                    values={options<BreakReason>('breakReason')}
                    selected={reason}
                    label={(value) => t(`breakReason.${value}`)}
                    onSelect={setReason}
                  />
                  <button type="button" className="link" onClick={() => setSkipped(true)}>
                    {t('today.breakSkip')}
                  </button>
                </div>
              )}
              <DayList day={day} onOpen={onOpenExercise} />
            </>
          ) : (
            <>
              <h1>{t('tab.today')}</h1>
              <p className="hint">
                {t(data.program_name === null ? 'today.noProgram' : 'today.noDays')}
              </p>
              <button data-coach="create-program" type="button" onClick={onPrograms}>
                {t(data.program_name === null ? 'today.createProgram' : 'programs.title')}
              </button>
            </>
          )}
          {status === 'failed' && <p className="error">{t('today.failed')}</p>}
          {day && (
            <>
              <button
                type="button"
                data-coach="start"
                className="bottom"
                disabled={busy}
                onClick={() => start(day.id)}
              >
                {t('today.start')}
              </button>
              {data.days.length > 1 && (
                <button
                  type="button"
                  className="secondary"
                  aria-expanded={choosing}
                  onClick={() => setChoosing(!choosing)}
                >
                  {t('today.otherDay')}
                </button>
              )}
              {choosing && (
                <Chips
                  name={t('today.otherDay')}
                  values={data.days.map((d) => d.id)}
                  selected={day.id}
                  label={(id) => data.days.find((d) => d.id === id)!.name}
                  onSelect={(id) => {
                    setDayId(id);
                    setChoosing(false);
                  }}
                />
              )}
            </>
          )}
          <button type="button" className="secondary" disabled={busy} onClick={() => start(null)}>
            {t('today.empty')}
          </button>
        </>
      )}
      {data.muscles && <MuscleBars muscles={data.muscles} />}
    </>
  );
}
