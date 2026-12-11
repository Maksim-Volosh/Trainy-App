import { useCallback, useState } from 'react';

import {
  changePlan,
  getToday,
  reportPain,
  type Area,
  startWorkout,
  type BreakReason,
  type MuscleVolume,
  type PlannedWorkout,
  type Today,
  type TodayDay,
} from '../api/client';
import { Cell, Chips, LoadError, Sheet, Skeleton } from '../components';
import {
  formatDate,
  formatNumber,
  formatTime,
  formatWeekday,
  formatWeight,
  today,
} from '../format';
import { options, t } from '../i18n';
import { useLoad } from '../useLoad';
import { PlanActions } from './PlanActions';
import { mainReason } from './conclusion';
import { LimitCard, PainSheet, WhatsNew } from './Pain';
import { PlateauSheet } from './Plateau';
import { askToReplace } from './replaceRequest';
import { ShortTimeSheet, usualBudget } from './ShortTime';
import { reasonText } from './SuggestionBlock';

interface Props {
  name: string;
  version: number;
  onWorkout: (id: number) => void;
  onOpenExercise: (id: number) => void;
  onPrograms: () => void;
  /** The sets of the week, in the progress tab. */
  onWeek: () => void;
}

function weekLine(muscles: MuscleVolume[]): string {
  const sum = (of: (m: MuscleVolume) => number) =>
    muscles.reduce((total, muscle) => total + of(muscle), 0);
  const done = formatNumber(sum((m) => m.sets));
  const plan = sum((m) => m.planned ?? 0);
  return plan ? t('today.week', { done, plan: formatNumber(plan) }) : t('today.weekDone', { done });
}

const PAUSE_ANSWERS: BreakReason[] = ['sick', 'injury', 'rest'];

function PauseAnswers(props: {
  name: string;
  selected: BreakReason | null;
  onSelect: (value: BreakReason) => void;
}) {
  return (
    <Chips
      name={props.name}
      values={PAUSE_ANSWERS}
      selected={props.selected}
      label={(value) => t(`today.pause.${value as 'sick' | 'injury' | 'rest'}`)}
      onSelect={props.onSelect}
    />
  );
}

function DayList({
  day,
  onOpen,
  onReplace,
  onPlateau,
}: {
  day: TodayDay;
  onOpen: (id: number) => void;
  onReplace: (id: number) => void;
  onPlateau: (id: number) => void;
}) {
  return (
    <ul className="list stack">
      {day.exercises.map((row) => {
        const changes = day.plan?.changes.filter((c) => c.exercise_id === row.exercise_id) ?? [];
        if (changes.some((c) => c.kind === 'removed')) return null;
        const sets = changes.find((c) => c.kind === 'sets')?.after;
        const suggestion = sets ? { ...row.suggestion, sets } : row.suggestion;
        const warning = suggestion.reasons.find((r) => r.code === 'injury_warning');
        const main = mainReason(suggestion);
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
                {row.pain && <em className="danger">{t('badge.pain')}</em>}
                {row.record_close && <em>{t('badge.record')}</em>}
                {suggestion.flags.includes('after_break') && <em>{t('badge.break')}</em>}
                {row.plateau && <em>{t('badge.plateau')}</em>}
              </span>
            </button>
            {row.plateau && (
              <button type="button" className="link" onClick={() => onPlateau(row.exercise_id)}>
                {t('plateau.try')}
              </button>
            )}
            {row.pain && (
              <button type="button" className="link" onClick={() => onReplace(row.exercise_id)}>
                {t('today.replaceToday')}
              </button>
            )}
          </li>
        );
      })}
    </ul>
  );
}

export function TodayScreen({
  name,
  version,
  onWorkout,
  onOpenExercise,
  onPrograms,
  onWeek,
}: Props) {
  const [dayId, setDayId] = useState<number | null>(null);
  const [reason, setReason] = useState<BreakReason | null>(null);
  const [skipped, setSkipped] = useState(false);
  const [reporting, setReporting] = useState(false);
  const [choosing, setChoosing] = useState(false);
  const [hurting, setHurting] = useState(false);
  const [stuck, setStuck] = useState<number | null>(null);
  const [status, setStatus] = useState<'idle' | 'starting' | 'failed'>('idle');
  // The time there is; null is as long as it takes.
  const [budget, setBudget] = useState<number | null>(null);
  const [shortening, setShortening] = useState(false);
  // A workout of a coming date is being started today.
  const [early, setEarly] = useState<PlannedWorkout | null>(null);

  const load = useCallback(() => {
    void version;
    return getToday(today(), dayId, reason, budget);
  }, [version, dayId, reason, budget]);
  const { data, error, reload } = useLoad<Today>(load);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;

  const start = (id: number | null) => {
    setStatus('starting');
    startWorkout(today(), id, reason, budget).then(
      (workout) => {
        setStatus('idle');
        setDayId(null);
        setReason(null);
        setSkipped(false);
        setReporting(false);
        setBudget(null);
        setShortening(false);
        onWorkout(workout.id);
      },
      () => setStatus('failed'),
    );
  };
  const busy = status === 'starting';
  // "All is well" closes the question; the other answers stay in sight.
  const answer = (value: BreakReason) => {
    // Where it hurts is asked first; the reason follows.
    if (value === 'injury') {
      setHurting(true);
      return;
    }
    setReason(value);
    if (value === 'rest') {
      setSkipped(true);
      setReporting(false);
    }
  };
  const { active, day } = data;
  const hurt = (area: Area) =>
    reportPain({ area, exercise_id: null, workout_id: null, today: today() }).then(
      () => {
        setReason('injury');
        setSkipped(true);
        setReporting(false);
        reload();
        return true;
      },
      () => false,
    );
  const away = data.last_workout
    ? Math.round((Date.parse(today()) - Date.parse(data.last_workout)) / 86_400_000)
    : 0;
  const breakAsk = t('today.breakAsk', { days: `${away}` });
  // On a rest day nothing is offered until the user asks for a day.
  const resting = data.rest_day && dayId === null;
  const planned = data.days.find((item) => item.id === day?.id)?.planned ?? null;
  const next = data.days
    .flatMap((item) => (item.planned ? [item.planned] : []))
    .sort((a, b) => a.on.localeCompare(b.on))[0];

  const begin = () => {
    if (planned && planned.on > today()) {
      setShortening(false);
      setEarly(planned);
    } else start(day!.id);
  };
  const removed = (day?.plan?.changes ?? []).filter((c) => c.kind === 'removed').map((c) => c.name);
  const countFor = (item: PlannedWorkout) => {
    setStatus('starting');
    changePlan({
      day_id: item.day_id,
      original_date: item.original_date,
      moved_to: today(),
      reason: null,
    }).then(
      () => start(item.day_id),
      () => setStatus('failed'),
    );
  };

  return (
    <>
      <p className="hint">{t('home.greeting', { name })}</p>
      {/* One question at a time: the pause and the missed workout come first. */}
      {!active &&
        !(day && !resting && (data.missed || (day.ask_break_reason && !skipped))) &&
        (data.limit_questions.length ? (
          <LimitCard
            key={data.limit_questions[0].id}
            limit={data.limit_questions[0]}
            onDone={reload}
          />
        ) : (
          data.whats_new && <WhatsNew onDone={reload} />
        ))}
      {active ? (
        <button type="button" onClick={() => onWorkout(active.id)}>
          {t('today.continue', { time: formatTime(active.started_at) })}
        </button>
      ) : (
        <>
          {resting && day ? (
            <>
              <div>
                <h1>{t('today.rest')}</h1>
                {next && (
                  <p className="hint">
                    {t('today.restNext', { name: next.day_name, date: formatWeekday(next.on) })}
                  </p>
                )}
              </div>
              <p>{t('today.restAsk')}</p>
              {data.days.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className="choice"
                  onClick={() => setDayId(item.id)}
                >
                  <strong>{item.name}</strong>
                  {item.planned && <small>{formatWeekday(item.planned.on)}</small>}
                </button>
              ))}
            </>
          ) : day ? (
            <>
              <div>
                <h1>{day.name}</h1>
                <p className="hint">
                  {[
                    t('today.dayOf', { number: `${day.number}`, total: `${day.total}` }),
                    ...(data.last_workout
                      ? [t('today.last', { date: formatDate(data.last_workout) })]
                      : []),
                  ].join(' · ')}
                </p>
                <button
                  type="button"
                  className="chip"
                  aria-haspopup="dialog"
                  onClick={() => {
                    setBudget(budget ?? usualBudget(day));
                    setShortening(true);
                  }}
                >
                  {day.plan && day.plan.changes.length > 0
                    ? t('today.shortened', { count: `${day.plan.minutes_estimate}` })
                    : t('today.minutes', { count: `${day.minutes}` })}
                </button>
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
                  <PauseAnswers name={breakAsk} selected={reason} onSelect={answer} />
                </div>
              )}
              <DayList
                day={day}
                onOpen={onOpenExercise}
                onReplace={(id) => {
                  askToReplace(id);
                  begin();
                }}
                onPlateau={setStuck}
              />
              {stuck !== null && (
                <PlateauSheet
                  exerciseId={stuck}
                  onClose={() => setStuck(null)}
                  onChanged={reload}
                  onToday={() => {
                    setStuck(null);
                    askToReplace(stuck);
                    begin();
                  }}
                />
              )}
              {removed.length > 0 && (
                <p className="hint">{t('today.removed', { names: removed.join(', ') })}</p>
              )}
              {shortening && (
                <ShortTimeSheet
                  day={day}
                  budget={budget}
                  busy={busy}
                  onBudget={setBudget}
                  onStart={begin}
                  onClose={() => setShortening(false)}
                />
              )}
              {day.can_report && !data.missed && !(day.ask_break_reason && !skipped) && (
                <>
                  <button
                    type="button"
                    className="link"
                    aria-expanded={reporting}
                    onClick={() => setReporting(!reporting)}
                  >
                    {t('today.pauseLink')}
                  </button>
                  {reporting && (
                    <PauseAnswers name={t('today.pauseLink')} selected={reason} onSelect={answer} />
                  )}
                </>
              )}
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
          {day && !resting && (
            <>
              <button
                type="button"
                data-coach="start"
                className="bottom"
                disabled={busy}
                onClick={begin}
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
          {data.rest_day && !resting && (
            <button type="button" className="link" onClick={() => setDayId(null)}>
              {t('today.restBack')}
            </button>
          )}
          {hurting && <PainSheet onArea={hurt} onClose={() => setHurting(false)} />}
          {early && (
            <Sheet
              title={t('today.earlyTitle', { date: formatWeekday(early.on) })}
              onClose={() => setEarly(null)}
            >
              <button
                type="button"
                className="choice"
                onClick={() => {
                  setEarly(null);
                  countFor(early);
                }}
              >
                <strong>{t('today.earlyCount')}</strong>
                <small>{t('today.earlyCountHint', { date: formatWeekday(early.on) })}</small>
              </button>
              <button
                type="button"
                className="choice"
                onClick={() => {
                  setEarly(null);
                  start(early.day_id);
                }}
              >
                <strong>{t('today.earlyKeep')}</strong>
                <small>{t('today.earlyKeepHint', { date: formatWeekday(early.on) })}</small>
              </button>
            </Sheet>
          )}
        </>
      )}
      {data.muscles && (
        <ul className="group">
          <li>
            <Cell title={weekLine(data.muscles)} onClick={onWeek} />
          </li>
        </ul>
      )}
    </>
  );
}
