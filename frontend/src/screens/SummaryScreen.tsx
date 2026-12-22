import { useCallback, useState } from 'react';

import {
  getProgressChanges,
  getWorkout,
  saveWorkoutDetails,
  type ProgressChange,
  type Workout,
} from '../api/client';
import { Chips, LoadError, Skeleton } from '../components';
import { RecordMark } from '../RecordMark';
import { formatWeight } from '../format';
import { t } from '../i18n';
import { Icon } from '../icons';
import { useLoad } from '../useLoad';
import { ShareButton } from '../ShareButton';
import { workoutCard } from '../share';
import { DoneExercises } from './DoneExercises';
import { SkippedList, WhySkipped } from './Skipped';
import { detailsOf } from './WorkoutScreen';

type Easier = NonNullable<Workout['felt_easier']>;
const ANSWERS: Easier[] = ['yes', 'no', 'as_usual'];
const ANSWER_KEYS = { yes: 'summary.yes', no: 'summary.no', as_usual: 'summary.asUsual' } as const;

type Status = ProgressChange['after'];
// From the worst to the best, the same order as in the message of the bot.
const ORDER: Status[] = ['decline', 'plateau', 'holding', 'slow', 'growing'];
const WAY_ICONS = { better: 'up', worse: 'down', unclear: 'search' } as const;

/** Whether a change is for the better; with little data on either side there is no telling. */
function wayOf(before: Status, after: Status): keyof typeof WAY_ICONS {
  if (before === 'low_data' || after === 'low_data') return 'unclear';
  return ORDER.indexOf(after) > ORDER.indexOf(before) ? 'better' : 'worse';
}

export function SummaryScreen({ id, onClose }: { id: number; onClose: () => void }) {
  const load = useCallback(() => getWorkout(id), [id]);
  const { data: workout, error, reload, replace } = useLoad(load);
  // A failed read only means no list of changes.
  const loadChanges = useCallback(() => getProgressChanges(id), [id]);
  const { data: changes } = useLoad(loadChanges);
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

  const allDone =
    workout.shortened &&
    workout.exercises.every(
      (item) =>
        item.sets.filter((s) => s.type !== 'warmup').length >=
        // Without weight there is no plan of sets: one is enough.
        (item.record_type === 'weighted' ? (item.plan?.sets ?? 1) : 1),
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
        <div className="card done-records" data-coach="cups">
          <h2>{t('summary.records')}</h2>
          {records.map(({ item, set, record }) => (
            <p key={set.id} className="record-line">
              <RecordMark
                record={record}
                set={set}
                share={{ exercise: item.name, day: workout.performed_on }}
              />
              <span>
                {item.name}: {formatWeight(set.weight)} × {set.reps}
                {record.form_returned && <small> · {t('workout.formBack')}</small>}
              </span>
            </p>
          ))}
        </div>
      )}

      {Array.isArray(changes) && changes.length > 0 && (
        <div className="card done-progress">
          <h2>{t('summary.progress')}</h2>
          <ul>
            {changes.map((change) => {
              const way = wayOf(change.before, change.after);
              return (
                <li key={change.exercise_id} className="progress-line">
                  <span className={`way ${way}`} role="img" aria-label={t(`summary.way.${way}`)}>
                    <Icon name={WAY_ICONS[way]} />
                  </span>
                  <span>
                    <strong>{change.name}</strong>
                    <span className="progress-change">
                      {change.before === 'low_data' ? (
                        <small>{t('summary.progressNew')}</small>
                      ) : (
                        <>
                          <span className={`status ${change.before}`}>
                            {t(`status.${change.before}`)}
                          </span>
                          {' → '}
                        </>
                      )}
                      <span className={`status ${change.after}`}>
                        {t(`status.${change.after}`)}
                      </span>
                    </span>
                  </span>
                </li>
              );
            })}
          </ul>
        </div>
      )}

      {exercises.length > 0 && <h2 className="label">{t('summary.exercises')}</h2>}
      {exercises.length > 0 && <DoneExercises items={exercises} />}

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

      <SkippedList workout={workout} />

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
      <ShareButton card={workoutCard(workout)} />
      <WhySkipped workout={workout} onAnswered={replace} />
      <button type="button" className="bottom" onClick={onClose}>
        {t('summary.close')}
      </button>
    </>
  );
}
