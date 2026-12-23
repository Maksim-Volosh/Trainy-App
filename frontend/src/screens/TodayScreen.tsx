import { useCallback, useState } from 'react';

import {
  changePlan,
  getToday,
  getWorkout,
  type Workout,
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
  formatDuration,
  formatWeight,
  today,
  formatStatus,
} from '../format';
import { options, t } from '../i18n';
import { useLoad } from '../useLoad';
import { DoneToday } from './DoneToday';
import { PlanActions } from './PlanActions';
import { mainReason, repsText } from './conclusion';
import { LightWeekOffer, WeekButton } from './LightWeek';
import { LimitCard, PainSheet, WhatsNew } from './Pain';
import { WhySheet } from './Why';
import { askToReplace, forgetReplace } from './replaceRequest';
import { ShortTimeSheet, usualBudget } from './ShortTime';
import { reasonText } from './SuggestionBlock';
import { Icon } from '../icons';

interface Props {
  name: string;
  version: number;
  /** The workout finished a moment ago: after midnight it is not of today any more. */
  finished?: number;
  onWorkout: (id: number) => void;
  onOpenExercise: (id: number) => void;
  onPrograms: () => void;
  /** The sets of the week, in the progress tab. */
  onWeek: () => void;
  /** The journal of weighings. */
  onBodyWeight: () => void;
  /** The «?» help, shown next to the title of the screen. */
  onHelp: () => void;
}

function weekLine(muscles: MuscleVolume[]): string {
  const sum = (of: (m: MuscleVolume) => number) =>
    muscles.reduce((total, muscle) => total + of(muscle), 0);
  const done = formatNumber(sum((m) => m.sets));
  const plan = sum((m) => m.planned ?? 0);
  return plan ? t('today.week', { done, plan: formatNumber(plan) }) : t('today.weekDone', { done });
}

/** Where the running workout stands: the exercise, the set and what is advised for it. */
function RunningNow({ id }: { id: number }) {
  const load = useCallback(() => getWorkout(id), [id]);
  const { data } = useLoad<Workout>(load);
  const item = data?.exercises.find((exercise) => exercise.planned.length > 0);
  if (!item) return null;
  const set = item.planned[0];
  const number = item.sets.length + 1;
  const total = item.sets.length + item.planned.length;
  const suggestion = item.suggestion;
  const main = suggestion ? mainReason(suggestion) : undefined;
  return (
    <div className="card">
      <p className="cell-title">{item.name}</p>
      <strong>
        {t('today.nowSet', { number: `${number}`, total: `${total}` })}
        {set.weight !== null && ` · ${formatWeight(set.weight)} × ${set.reps}`}
        {set.type === 'warmup' && ` (${t('set.warmup')})`}
      </strong>
      {suggestion && main && <small>{reasonText(main, suggestion)}</small>}
    </div>
  );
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
    <ul className="group numbered">
      {day.exercises.map((row) => {
        const changes = day.plan?.changes.filter((c) => c.exercise_id === row.exercise_id) ?? [];
        if (changes.some((c) => c.kind === 'removed')) return null;
        const sets = changes.find((c) => c.kind === 'sets')?.after;
        const suggestion = sets ? { ...row.suggestion, sets } : row.suggestion;
        const warning = suggestion.reasons.find((r) => r.code === 'injury_warning');
        const main = mainReason(suggestion);
        const afterBreak = suggestion.flags.includes('after_break');
        return (
          <li key={row.exercise_id}>
            <button
              type="button"
              data-coach="today-row"
              className="cell today-row"
              onClick={() => onOpen(row.exercise_id)}
            >
              <span className="cell-main">
                <span className="cell-title">{row.name}</span>
                <strong
                  className={
                    suggestion.weight === null && row.record_type === 'weighted'
                      ? 'no-weight'
                      : undefined
                  }
                >
                  {row.record_type !== 'weighted' && suggestion.reps_low === 0
                    ? t('today.noGoal')
                    : row.record_type === 'reps' || row.record_type === 'flex'
                      ? t('timed.goalReps', {
                          sets: formatNumber(suggestion.sets),
                          reps: `${suggestion.reps_low}–${suggestion.reps_high}`,
                        })
                      : row.record_type !== 'weighted'
                        ? row.record_type === 'cardio' && suggestion.reps_low < 60
                          ? t('today.noGoal')
                          : t('today.goalTime', { time: formatDuration(suggestion.reps_low) })
                        : suggestion.weight === null
                          ? t('today.firstTime')
                          : t(suggestion.targets ? 'today.targetEven' : 'today.target', {
                              weight: formatWeight(suggestion.weight),
                              reps: repsText(suggestion),
                              sets: formatNumber(suggestion.sets),
                            })}
                </strong>
                {suggestion.weight !== null && row.record_type === 'weighted' && main && (
                  <small>
                    {/* The words of the range would argue with the goal of every set. */}
                    {suggestion.targets && suggestion.main === 'add_reps'
                      ? t('even.grow')
                      : reasonText(main, suggestion)}
                  </small>
                )}
                {warning && <small className="error">{reasonText(warning, suggestion)}</small>}
              </span>
              <span className="chevron">
                <Icon name="chevronRight" />
              </span>
            </button>
            {(row.pain || row.record_close || afterBreak || row.stall) && (
              <div className="marks">
                {row.pain && <span className="status pain">{t('badge.pain')}</span>}
                {row.record_close && <span className="status">{t('badge.record')}</span>}
                {afterBreak && <span className="status">{t('badge.break')}</span>}
                {row.stall && (
                  <button
                    type="button"
                    className={`status ${row.stall}`}
                    aria-haspopup="dialog"
                    onClick={() => onPlateau(row.exercise_id)}
                  >
                    {formatStatus(row.stall, row.stall_since)}
                    <Icon name="chevronRight" />
                  </button>
                )}
                {row.pain && (
                  <button
                    type="button"
                    className="status action"
                    onClick={() => onReplace(row.exercise_id)}
                  >
                    {t('today.replaceToday')}
                  </button>
                )}
              </div>
            )}
          </li>
        );
      })}
    </ul>
  );
}

// What was chosen today survives a step to an exercise card and back, and closing the app; a new
// day starts clean.
const KEPT_KEY = 'trainy.today-choices';

function readKept(): { on: string; values: Record<string, unknown> } {
  try {
    const stored = JSON.parse(localStorage.getItem(KEPT_KEY) ?? 'null');
    if (stored?.on === today() && typeof stored.values === 'object') return stored;
  } catch {
    // A damaged record is the same as none.
  }
  return { on: today(), values: {} };
}

export function forgetChoices() {
  localStorage.removeItem(KEPT_KEY);
}

function useKept<T>(key: string, initial: T): [T, (next: T) => void] {
  const [value, setValue] = useState<T>(() =>
    key in readKept().values ? (readKept().values[key] as T) : initial,
  );
  const set = useCallback(
    (next: T) => {
      const stored = readKept();
      stored.values[key] = next;
      localStorage.setItem(KEPT_KEY, JSON.stringify(stored));
      setValue(next);
    },
    [key],
  );
  return [value, set];
}

function Title({ children, onHelp }: { children: string; onHelp: () => void }) {
  return (
    <div className="today-title">
      <h1>{children}</h1>
      <button
        type="button"
        className="help"
        aria-label={t('guide.title')}
        data-coach="today-help"
        onClick={onHelp}
      >
        ?
      </button>
    </div>
  );
}

export function TodayScreen({
  name,
  version,
  finished,
  onWorkout,
  onOpenExercise,
  onPrograms,
  onWeek,
  onBodyWeight,
  onHelp,
}: Props) {
  const [dayId, setDayId] = useKept<number | null>('dayId', null);
  const [reason, setReason] = useKept<BreakReason | null>('reason', null);
  const [skipped, setSkipped] = useKept('skipped', false);
  // The panel of everything but the next day of the program, and the step inside it.
  const [other, setOther] = useState<'menu' | 'days' | 'pause' | null>(null);
  const [hurting, setHurting] = useState(false);
  const [stuck, setStuck] = useState<number | null>(null);
  const [status, setStatus] = useState<'idle' | 'starting' | 'failed'>('idle');
  // The time there is; null is as long as it takes.
  const [budget, setBudget] = useKept<number | null>('budget', null);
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
    setOther(null);
    if (value === 'injury') {
      setHurting(true);
      return;
    }
    setReason(value);
    if (value === 'rest') {
      setSkipped(true);
    }
  };
  const { active, day } = data;
  // A finished workout of today is shown as done instead of offering the next one.
  const doneId = finished ?? data.done_today;
  const done = doneId !== null && !active && dayId === null;
  const hurt = (area: Area) =>
    reportPain({ area, exercise_id: null, workout_id: null, today: today() }).then(
      () => {
        setReason('injury');
        setSkipped(true);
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

  const dayChoices = data.days.map((item) => (
    <button
      key={item.id}
      type="button"
      className="choice"
      aria-pressed={item.id === day?.id}
      onClick={() => {
        setDayId(item.id);
        setOther(null);
      }}
    >
      <strong>{item.name}</strong>
    </button>
  ));

  const begin = () => {
    if (planned && planned.on > today()) {
      setShortening(false);
      setEarly(planned);
    } else start(day!.id);
  };
  // A pause is asked about in the panel only when no card on the screen asks already.
  const canPause =
    !!day && !resting && day.can_report && !data.missed && !(day.ask_break_reason && !skipped);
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

  const asking = !!day && !resting && (!!data.missed || (day.ask_break_reason && !skipped));
  // The offer waits until nothing else is asked or advised.
  const offersWeek =
    data.light_week.offer &&
    !active &&
    !done &&
    !asking &&
    !data.limit_questions.length &&
    !data.whats_new &&
    !data.tired_streak;
  // Under the title of a day it is a chip; without one it is a row below.
  const weekRow = !active && (done || !day) && data.last_workout !== null;

  return (
    <>
      {/* No greeting on the page; screen readers still hear it. */}
      <p className="sr-only">{t('home.greeting', { name })}</p>
      {/* One question at a time: the pause and the missed workout come first. */}
      {!active &&
        !asking &&
        (data.limit_questions.length ? (
          <LimitCard
            key={data.limit_questions[0].id}
            limit={data.limit_questions[0]}
            onDone={reload}
          />
        ) : (
          data.whats_new && <WhatsNew onDone={reload} />
        ))}
      {!active && !done && data.tired_streak && (
        <div className="card">
          <h2>{t('tired.title')}</h2>
          <p>{t('tired.text')}</p>
        </div>
      )}
      {offersWeek && <LightWeekOffer onChanged={reload} />}
      {!active && !done && data.weigh_in_due && (
        <div className="card">
          <h2>{t('weigh.title')}</h2>
          <p>{t('weigh.text')}</p>
          <button type="button" className="secondary" onClick={onBodyWeight}>
            {t('weigh.open')}
          </button>
        </div>
      )}
      {active ? (
        <>
          <div className="head">
            <Title onHelp={onHelp}>{t('today.running')}</Title>
            <p className="hint">{t('today.startedAt', { time: formatTime(active.started_at) })}</p>
          </div>
          <RunningNow id={active.id} />
          <button type="button" onClick={() => onWorkout(active.id)}>
            {t('today.continue')}
          </button>
        </>
      ) : done ? (
        <DoneToday key={doneId} id={doneId} version={version} />
      ) : (
        <>
          {resting && day ? (
            <>
              <div className="head">
                <Title onHelp={onHelp}>{t('today.rest')}</Title>
                {next && (
                  <p className="hint">
                    {t('today.restNext', { name: next.day_name, date: formatWeekday(next.on) })}
                  </p>
                )}
                <div className="chips head-chips">
                  <WeekButton week={data.light_week} onChanged={reload} />
                </div>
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
              <div className="head">
                <Title onHelp={onHelp}>{day.name}</Title>
                <p className="hint">
                  {[
                    t('today.dayOf', { number: `${day.number}`, total: `${day.total}` }),
                    ...(data.last_workout
                      ? [t('today.last', { date: formatDate(data.last_workout) })]
                      : []),
                  ].join(' · ')}
                </p>
                <div className="chips head-chips">
                  <button
                    type="button"
                    data-coach="short-time"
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
                  <WeekButton week={data.light_week} onChanged={reload} />
                </div>
                {data.light_week.on && <p className="hint">{t('lightWeek.reminder')}</p>}
                {data.due_day_name && (
                  <p className="hint day-note">
                    {t('today.dueDay', { due: data.due_day_name, chosen: day.name })}{' '}
                    <button type="button" className="link inline" onClick={() => setDayId(null)}>
                      {t('today.backToDue', { due: data.due_day_name })}
                    </button>
                  </p>
                )}
                {(reason === 'sick' || reason === 'injury') && (
                  <p className="hint">{t(`today.noted.${reason}`)}</p>
                )}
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
                  // The button is there because it hurt last time: no need to ask why.
                  askToReplace(id, 'discomfort');
                  begin();
                }}
                onPlateau={setStuck}
              />
              {stuck !== null && (
                <WhySheet
                  exerciseId={stuck}
                  onClose={() => setStuck(null)}
                  onChanged={reload}
                  onToday={() => {
                    setStuck(null);
                    askToReplace(stuck, 'preference');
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
            </>
          ) : (
            <>
              <Title onHelp={onHelp}>{t('tab.today')}</Title>
              <p className="hint">
                {t(data.program_name === null ? 'today.noProgram' : 'today.noDays')}
              </p>
              <button data-coach="create-program" type="button" onClick={onPrograms}>
                {t(data.program_name === null ? 'today.createProgram' : 'programs.title')}
              </button>
            </>
          )}
          {status === 'failed' && <p className="error">{t('today.failed')}</p>}
          {!day && (
            <button type="button" className="secondary" disabled={busy} onClick={() => start(null)}>
              {t('today.empty')}
            </button>
          )}
          {other && (
            <Sheet title={t('today.other')} onClose={() => setOther(null)}>
              {other === 'menu' && (
                <>
                  {day && !resting && data.days.length > 1 && (
                    <button type="button" className="choice" onClick={() => setOther('days')}>
                      <strong>{t('today.otherDay')}</strong>
                      <small>{t('today.otherDayHint')}</small>
                    </button>
                  )}
                  <button
                    type="button"
                    className="choice"
                    disabled={busy}
                    onClick={() => {
                      setOther(null);
                      start(null);
                    }}
                  >
                    <strong>{t('today.empty')}</strong>
                    <small>{t('today.emptyHint')}</small>
                  </button>
                  {canPause && (
                    <button type="button" className="choice" onClick={() => setOther('pause')}>
                      <strong>{t('today.pauseChoice')}</strong>
                      <small>{t('today.pauseHint')}</small>
                    </button>
                  )}
                  {data.rest_day && !resting && (
                    <button
                      type="button"
                      className="choice"
                      onClick={() => {
                        setOther(null);
                        setDayId(null);
                      }}
                    >
                      <strong>{t('today.restBack')}</strong>
                    </button>
                  )}
                </>
              )}
              {other === 'days' && dayChoices}
              {other === 'pause' && (
                <PauseAnswers name={t('today.pauseChoice')} selected={reason} onSelect={answer} />
              )}
            </Sheet>
          )}
          {hurting && <PainSheet onArea={hurt} onClose={() => setHurting(false)} />}
          {early && (
            <Sheet
              title={t('today.earlyTitle', { date: formatWeekday(early.on) })}
              onClose={() => {
                forgetReplace();
                setEarly(null);
              }}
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
      {((!active && data.muscles) ||
        (!active && day && !done) ||
        weekRow ||
        (done && data.days.length > 1)) && (
        <ul className="group">
          {!active && day && !done && (
            <li>
              <Cell title={t('today.other')} onClick={() => setOther('menu')} />
            </li>
          )}
          {done && data.days.length > 1 && (
            <li>
              <Cell title={t('today.otherDay')} onClick={() => setOther('days')} />
            </li>
          )}
          {weekRow && (
            <li>
              <WeekButton row week={data.light_week} onChanged={reload} />
            </li>
          )}
          {!active && data.muscles && (
            <li>
              <Cell title={weekLine(data.muscles)} onClick={onWeek} />
            </li>
          )}
        </ul>
      )}
      {done && other === 'days' && (
        <Sheet title={t('today.otherDay')} onClose={() => setOther(null)}>
          {dayChoices}
        </Sheet>
      )}
      {done && (
        <div className="dock">
          <button type="button" data-coach="start" disabled={busy} onClick={() => start(null)}>
            {t('done.clean')}
          </button>
        </div>
      )}
      {!active && day && !resting && !done && (
        <div className="dock">
          <button type="button" data-coach="start" disabled={busy} onClick={begin}>
            {t('today.start')}
          </button>
        </div>
      )}
    </>
  );
}
