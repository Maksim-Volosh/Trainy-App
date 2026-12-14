import { useCallback, useState } from 'react';

import {
  easeWorkoutExercise,
  getWorkout,
  saveWorkoutDetails,
  type Hardship,
  type Workout,
} from '../api/client';
import { Chips, Cup, LoadError, Skeleton } from '../components';
import { formatSet, formatWeight } from '../format';
import { t } from '../i18n';
import { Icon } from '../icons';
import { useLoad } from '../useLoad';
import { hardshipName } from './Hardship';
import { detailsOf } from './WorkoutScreen';

type Easier = NonNullable<Workout['felt_easier']>;
const ANSWERS: Easier[] = ['yes', 'no', 'as_usual'];
const ANSWER_KEYS = { yes: 'summary.yes', no: 'summary.no', as_usual: 'summary.asUsual' } as const;

const HARDSHIPS: Hardship[] = ['no_energy', 'sick', 'no_time', 'discomfort'];

export function SummaryScreen({ id, onClose }: { id: number; onClose: () => void }) {
  const load = useCallback(() => getWorkout(id), [id]);
  const { data: workout, error, reload } = useLoad(load);
  const [answer, setAnswer] = useState<Easier | null>(null);
  const [note, setNote] = useState<string>();
  const [failed, setFailed] = useState(false);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!workout) return <Skeleton />;

  const exercises = workout.exercises.filter((item) => item.sets.length > 0);
  const sets = exercises.reduce((total, item) => total + item.sets.length, 0);
  const records = exercises.flatMap((item) =>
    item.sets.flatMap((set) => (set.record ? [{ item, set, record: set.record }] : [])),
  );
  const minutes =
    workout.started_at && workout.finished_at
      ? Math.round((Date.parse(workout.finished_at) - Date.parse(workout.started_at)) / 60000)
      : null;

  const working = (item: Workout['exercises'][number]) =>
    item.sets.filter((s) => s.type !== 'warmup').length;
  // Planned but not even started: shown as skipped, the reason is asked below.
  const untouched = workout.exercises.filter((item) => item.sets.length === 0);
  // One question at a time: what got in the way of the first exercise skipped or left short.
  const short = workout.exercises.find(
    (item) => item.hardship === null && item.plan !== null && working(item) < item.plan.sets,
  );

  const allDone =
    workout.shortened &&
    workout.exercises.every(
      (item) => item.sets.filter((s) => s.type !== 'warmup').length >= (item.plan?.sets ?? 1),
    );

  const save = (change: { felt_easier?: Easier; note?: string | null }) =>
    saveWorkoutDetails(id, {
      ...detailsOf(workout),
      felt_easier: change.felt_easier ?? answer ?? workout.felt_easier,
      note: change.note !== undefined ? change.note : (note?.trim() ?? workout.note) || null,
    }).then(
      () => setFailed(false),
      () => setFailed(true),
    );

  return (
    <>
      <div className="done-head">
        <span className="done-mark" aria-hidden="true">
          <Icon name="check" />
        </span>
        <h1>{t('summary.title')}</h1>
      </div>
      <ul className="done-stats">
        {minutes !== null && (
          <li>
            <strong>{minutes}</strong>
            <span>{t('done.minutes')}</span>
          </li>
        )}
        <li>
          <strong>{exercises.length}</strong>
          <span>{t('done.exercises')}</span>
        </li>
        <li>
          <strong>{sets}</strong>
          <span>{t('done.sets')}</span>
        </li>
      </ul>
      {allDone && <p className="hint">{t('summary.short')}</p>}

      {records.length > 0 && (
        <div className="card done-records">
          <h2>{t('summary.records')}</h2>
          {records.map(({ item, set, record }) => (
            <p key={set.id} className="record-line">
              <Cup color={record.color} />
              <span>
                {item.name}: {formatWeight(set.weight)} × {set.reps}
                {record.form_returned && <small> · {t('workout.formBack')}</small>}
              </span>
            </p>
          ))}
        </div>
      )}

      {exercises.length > 0 && <h2 className="label">{t('summary.exercises')}</h2>}
      {exercises.length > 0 && (
        <ul className="group">
          {exercises.map((item) => (
            <li key={item.id} className="summary-row">
              <strong>{item.name}</strong>
              <small>{item.sets.map(formatSet).join(' · ')}</small>
            </li>
          ))}
        </ul>
      )}

      {workout.easier_than_usual && workout.felt_easier === null && (
        <div className="card">
          <p>{t('summary.easier')}</p>
          <Chips
            name={t('summary.easier')}
            values={ANSWERS}
            selected={answer}
            label={(value) => t(ANSWER_KEYS[value])}
            onSelect={(value) => {
              setAnswer(value);
              void save({ felt_easier: value });
            }}
          />
          <small>{t('summary.easierHint')}</small>
        </div>
      )}

      {workout.removed.length + untouched.length > 0 && (
        <>
          <h2 className="label">{t('summary.skipped')}</h2>
          <ul className="group">
            {workout.removed.map((item) => (
              <li key={item.exercise_id} className="summary-row">
                <strong>{item.name}</strong>
                {item.reason && <small>{hardshipName(item.reason)}</small>}
              </li>
            ))}
            {untouched.map((item) => (
              <li key={`u${item.id}`} className="summary-row">
                <strong>{item.name}</strong>
                {item.hardship && <small>{hardshipName(item.hardship)}</small>}
              </li>
            ))}
          </ul>
        </>
      )}

      <label>
        {t('workout.note')}
        <textarea
          value={note ?? workout.note ?? ''}
          rows={2}
          maxLength={500}
          onChange={(event) => setNote(event.target.value)}
          onBlur={() => note !== undefined && void save({ note: note.trim() || null })}
        />
      </label>
      {failed && <p className="error">{t('notSaved')}</p>}
      {short && (
        <div className="card">
          <p>
            {t(short.sets.length === 0 ? 'summary.whySkipped' : 'summary.hindered', {
              name: short.name,
            })}
          </p>
          <Chips
            name={t(short.sets.length === 0 ? 'summary.whySkipped' : 'summary.hindered', {
              name: short.name,
            })}
            values={HARDSHIPS}
            selected={null}
            label={hardshipName}
            onSelect={(value) => void easeWorkoutExercise(id, short.id, value).then(reload)}
          />
          <small>{t('summary.hinderedHint')}</small>
        </div>
      )}

      <button type="button" className="bottom" onClick={onClose}>
        {t('summary.close')}
      </button>
    </>
  );
}
