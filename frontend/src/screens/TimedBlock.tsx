import { useEffect, useRef, useState } from 'react';

import type { WorkoutExercise } from '../api/client';
import { confirm, haptic } from '../telegram';
import { formatDuration, formatNumber, formatTimedSet, parseNumber } from '../format';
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
  // A program made before time goals had reps here: under a minute is no goal for cardio.
  const planned = item.plan?.reps_low;
  const goal = cardio && planned !== undefined && planned < 60 ? undefined : planned;
  const start = last?.reps ?? goal ?? (cardio ? 20 * 60 : 30);
  const [amount, setAmount] = useState(cardio ? formatNumber(Math.round(start / 60)) : `${start}`);
  const [distance, setDistance] = useState(
    cardio && last?.distance_km ? formatNumber(last.distance_km) : '',
  );
  const [sending, setSending] = useState(false);
  const key = useRef(crypto.randomUUID());

  const amountValue = parseNumber(amount);
  const km = distance.trim() === '' ? null : parseNumber(distance);
  const seconds = amountValue === null ? null : Math.round(amountValue * (cardio ? 60 : 1));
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
      },
      false,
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
        {goal !== undefined && goal > 0 && (
          <small>{t('timed.goal', { time: formatDuration(goal) })}</small>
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
          <li key={set.id}>
            <span className="set-done">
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
      {active && (
        <div className="entry">
          <div className="entry-head">
            <strong>{t('workout.set', { number: `${item.sets.length + 1}` })}</strong>
          </div>
          <div className="steppers">
            <Stepper
              label={t(cardio ? 'timed.minutes' : 'timed.seconds')}
              caption={t(cardio ? 'timed.minutes' : 'timed.seconds')}
              value={amount}
              step={cardio ? 1 : 5}
              min={0}
              mode="decimal"
              onChange={setAmount}
            />
            {cardio && (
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
          {!cardio && <Stopwatch onStop={(taken) => setAmount(`${taken}`)} />}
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
