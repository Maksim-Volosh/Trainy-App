import { useEffect, useRef, useState } from 'react';

import type { WorkoutExercise } from '../api/client';
import { confirm, haptic } from '../telegram';
import { formatDuration, formatNumber, formatTimedSet, parseNumber } from '../format';
import { distanceFromDisplay, distanceToDisplay } from '../units';
import { t } from '../i18n';
import { Icon } from '../icons';
import type { ExerciseActions } from './ExerciseBlock';
import { Stepper } from './SetRow';

interface Props {
  item: WorkoutExercise;
  active: boolean;
  actions: ExerciseActions;
  onNext?: () => void;
}

/** A stopwatch for a plank or a hang: stopped, it puts the seconds into the field. */
function Stopwatch({ onStop }: { onStop: (seconds: number) => void }) {
  const [started, setStarted] = useState<number | null>(null);
  const [now, setNow] = useState(0);
  useEffect(() => {
    if (started === null) return;
    const timer = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(timer);
  }, [started]);
  const seconds = started === null ? 0 : Math.max(0, Math.round((now - started) / 1000));
  return (
    <button
      type="button"
      className="secondary"
      aria-live="off"
      onClick={() => {
        if (started === null) {
          setNow(Date.now());
          setStarted(Date.now());
        } else {
          onStop(Math.max(1, Math.round((Date.now() - started) / 1000)));
          setStarted(null);
        }
      }}
    >
      <Icon name="timer" />
      {started === null ? t('timed.start') : t('timed.stop', { time: formatDuration(seconds) })}
    </button>
  );
}

/** An exercise that is written down by time: a plank, a run, a bike. No weight, no advice. */
export function TimedBlock({ item, active, actions, onNext }: Props) {
  const cardio = item.record_type === 'cardio';
  const last = item.recent[0]?.sets.at(-1);
  // Repetitions only never use the clock, time and cardio always, the rest ask.
  const [mode, setMode] = useState<'reps' | 'seconds'>(
    item.record_type === 'reps'
      ? 'reps'
      : item.record_type === 'flex'
        ? last?.timed
          ? 'seconds'
          : 'reps'
        : 'seconds',
  );
  const byTime = mode === 'seconds';
  // A program made before time goals had reps here: under a minute is no goal for cardio.
  const planned = item.plan?.reps_low;
  const goal = !planned || (cardio && planned < 60) ? undefined : planned;
  const reps = item.record_type === 'reps' || item.record_type === 'flex';
  const lastFits = last !== undefined && (!last.timed === !byTime || item.record_type !== 'flex');
  const start = lastFits
    ? last.reps
    : byTime
      ? (goal ?? (cardio ? 20 * 60 : 30))
      : item.plan?.reps_high || 10;
  const [amount, setAmount] = useState(cardio ? formatNumber(Math.round(start / 60)) : `${start}`);
  const [distance, setDistance] = useState(
    cardio && item.has_distance && last?.distance_km
      ? formatNumber(distanceToDisplay(last.distance_km))
      : '',
  );
  const [sending, setSending] = useState(false);
  const key = useRef(crypto.randomUUID());

  const amountValue = parseNumber(amount);
  const typedDistance = !item.has_distance || distance.trim() === '' ? null : parseNumber(distance);
  const km = typedDistance === null ? null : distanceFromDisplay(typedDistance);
  const seconds = amountValue === null ? null : Math.round(amountValue * (cardio ? 60 : 1));
  const timed = item.record_type === 'flex' && byTime;
  const valid = seconds !== null && seconds > 0 && (distance.trim() === '' || km !== null);

  const log = async () => {
    if (!valid) return;
    setSending(true);
    const done = await actions.log(
      {
        type: 'work',
        weight: 0,
        reps: seconds,
        reps_in_reserve: null,
        note: null,
        distance_km: km,
        timed,
      },
      // Cardio has no rest after it: the same flag as for a drop set.
      cardio,
      key.current,
    );
    setSending(false);
    if (done) {
      key.current = crypto.randomUUID();
      haptic('success');
    }
  };

  const removeExercise = async () => {
    if (!item.sets.length || (await confirm(t('workout.removeConfirm')))) actions.removeExercise();
  };

  return (
    <section className="exercise" aria-label={item.name}>
      <header>
        <h2>{item.name}</h2>
        {!reps && goal !== undefined && goal > 0 && (
          <small>{t('timed.goal', { time: formatDuration(goal) })}</small>
        )}
        {reps && item.plan && item.plan.reps_low > 0 && (
          <small>
            {t('timed.goalReps', {
              sets: `${item.plan.sets}`,
              reps:
                item.plan.reps_low === item.plan.reps_high
                  ? `${item.plan.reps_low}`
                  : `${item.plan.reps_low}–${item.plan.reps_high}`,
            })}
          </small>
        )}
      </header>
      <div className="exercise-links">
        <button type="button" className="secondary" onClick={actions.open}>
          {t('workout.about')}
        </button>
        <button type="button" className="secondary" onClick={actions.history}>
          {t('workout.history')}
        </button>
      </div>
      {last && (
        <p className="hint">{t('timed.last', { text: formatTimedSet(last, item.record_type) })}</p>
      )}
      <ul className="list sets">
        {item.sets.map((set, index) => (
          <li key={set.id} className="timed-set">
            <span className="timed-done">
              <span className="set-type done">{index + 1}</span>
              <span>{formatTimedSet(set, item.record_type)}</span>
            </span>
            {active && (
              <button
                type="button"
                className="icon drop"
                aria-label={t('workout.deleteSet')}
                onClick={() => void actions.remove(set.id)}
              >
                <Icon name="close" />
              </button>
            )}
          </li>
        ))}
      </ul>
      {/* One run is one set: to write it again, delete it first. */}
      {active && !(cardio && item.sets.length > 0) && (
        <div className="entry">
          <div className="entry-head">
            <strong>{t('workout.set', { number: `${item.sets.length + 1}` })}</strong>
          </div>
          {item.record_type === 'flex' && (
            <div className="chips" role="group" aria-label={t('form.recordType')}>
              {(['reps', 'seconds'] as const).map((value) => (
                <button
                  key={value}
                  type="button"
                  className="chip"
                  aria-pressed={mode === value}
                  onClick={() => {
                    setMode(value);
                    setAmount(value === 'reps' ? `${item.plan?.reps_high || 10}` : `${goal ?? 30}`);
                  }}
                >
                  {t(value === 'reps' ? 'timed.byReps' : 'timed.bySeconds')}
                </button>
              ))}
            </div>
          )}
          <div className="steppers">
            <Stepper
              label={t(byTime ? (cardio ? 'timed.minutes' : 'timed.seconds') : 'timed.reps')}
              caption={t(byTime ? (cardio ? 'timed.minutes' : 'timed.seconds') : 'timed.reps')}
              value={amount}
              step={byTime ? (cardio ? 1 : 5) : 1}
              min={0}
              mode="decimal"
              onChange={setAmount}
            />
            {cardio && item.has_distance && (
              <Stepper
                label={t('timed.km')}
                caption={t('timed.kmOptional')}
                value={distance}
                step={0.5}
                min={0}
                mode="decimal"
                onChange={setDistance}
              />
            )}
          </div>
          {byTime && !cardio && <Stopwatch onStop={(taken) => setAmount(`${taken}`)} />}
          <button
            type="button"
            className="log"
            disabled={!valid || sending}
            onClick={() => void log()}
          >
            <Icon name="check" />
            {t('timed.log')}
          </button>
        </div>
      )}
      {active && onNext && item.sets.length > 0 && (
        <button type="button" className="log" onClick={onNext}>
          {t('workout.next')}
          <Icon name="chevronRight" />
        </button>
      )}
      {active && (
        <div className="tools">
          <button type="button" className="secondary" onClick={() => void removeExercise()}>
            {t('timed.remove')}
          </button>
        </div>
      )}
    </section>
  );
}
