import { useState } from 'react';

import { easeWorkoutExercise, type Hardship, type Workout } from '../api/client';
import { Chips } from '../components';
import { t } from '../i18n';
import { Icon } from '../icons';

const REASONS = ['no_energy', 'sick', 'no_time', 'discomfort', 'none'] as const;
type Answer = (typeof REASONS)[number];
/** The last workout whose question was closed with «Просто так»: nothing to store for it. */
const CLOSED_KEY = 'trainy.hinderedClosed';

type Item = Workout['exercises'][number];

/** The workout is over, so the reasons are said in the past. */
const pastReason = (reason: Hardship | 'none') => t(`hardship.past.${reason}`);

const working = (item: Item) => item.sets.filter((s) => s.type !== 'warmup').length;

/** Pain marked during the workout is a reason already named. */
const reasonOf = (item: Item): Hardship | null =>
  item.hardship ?? (item.pain_today ? 'discomfort' : null);

/**
 * Planned, not finished, and nobody knows why. What the user chose to skip, with a reason or
 * without one, is not here: it has left the workout. Neither is an exercise that was replaced.
 */
export function unfinishedOf(workout: Workout): Item[] {
  const replaced = new Set(workout.exercises.map((item) => item.replaced_name));
  return workout.exercises.filter((item) => {
    if (reasonOf(item) || replaced.has(item.name)) return false;
    if (item.sets.length === 0) return true;
    // Without weight there is no plan of sets to fall short of.
    return item.record_type === 'weighted' && !!item.plan && working(item) < item.plan.sets;
  });
}

/** The list «Пропущено», with the reason where it is known. */
export function SkippedList({ workout }: { workout: Workout }) {
  const untouched = workout.exercises.filter((item) => item.sets.length === 0);
  const rows = [
    ...workout.removed.map((item) => ({
      key: `r${item.exercise_id}`,
      name: item.name,
      reason: item.reason,
    })),
    ...untouched.map((item) => ({ key: `u${item.id}`, name: item.name, reason: reasonOf(item) })),
  ];
  if (!rows.length) return null;
  return (
    <>
      <h2 className="label">{t('summary.skipped')}</h2>
      <ul className="group">
        {rows.map((row) => (
          <li key={row.key} className="summary-row">
            <strong>{row.name}</strong>
            {row.reason && <small>{pastReason(row.reason)}</small>}
          </li>
        ))}
      </ul>
    </>
  );
}

/** One question for everything left undone: the cause is usually the same. */
export function WhySkipped(props: { workout: Workout; onAnswered: (workout: Workout) => void }) {
  const { workout, onAnswered } = props;
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);
  const items = unfinishedOf(workout);

  const choose = async (reason: Answer) => {
    if (saving) return;
    setFailed(false);
    if (reason === 'none') {
      localStorage.setItem(CLOSED_KEY, `${workout.id}`);
      setAnswer(reason);
      return;
    }
    setSaving(true);
    let latest: Workout | undefined;
    try {
      for (const item of items) latest = await easeWorkoutExercise(workout.id, item.id, reason);
      setAnswer(reason);
    } catch {
      setFailed(true);
    }
    setSaving(false);
    // After a failure only what is still without a reason is asked about again.
    if (latest) onAnswered(latest);
  };

  if (answer) {
    return (
      <p className="beat" role="status">
        <Icon name="check" />
        <span>{t('summary.noted', { reason: pastReason(answer).toLowerCase() })}</span>
      </p>
    );
  }
  if (!items.length || localStorage.getItem(CLOSED_KEY) === `${workout.id}`) return null;
  return (
    <div className="card">
      <h2>{t('summary.notAll')}</h2>
      <ul className="unfinished">
        {items.map((item) => (
          <li key={item.id}>
            <span>{item.name}</span>
            <small>
              {item.sets.length === 0
                ? t('summary.notStarted')
                : t('summary.setsDone', { done: `${working(item)}`, sets: `${item.plan?.sets}` })}
            </small>
          </li>
        ))}
      </ul>
      <p>{t('summary.hindered')}</p>
      <Chips
        name={t('summary.hindered')}
        values={[...REASONS]}
        selected={null}
        label={pastReason}
        onSelect={(value) => void choose(value)}
      />
      {failed && <p className="error">{t('notSaved')}</p>}
      <small>{t('summary.hinderedHint')}</small>
    </div>
  );
}
