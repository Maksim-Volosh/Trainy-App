import { useState } from 'react';

import type { Workout, WorkoutDetails } from '../api/client';
import { Chips } from '../components';
import { t } from '../i18n';

type Easier = NonNullable<Workout['felt_easier']>;
const ANSWERS: Easier[] = ['yes', 'no', 'as_usual'];
const ANSWER_KEYS = { yes: 'summary.yes', no: 'summary.no', as_usual: 'summary.asUsual' } as const;

interface Props {
  workout: Workout;
  onSave: (change: Partial<WorkoutDetails>) => Promise<void>;
}

/** «Was it easier than usual?»: asked when the numbers say so, and gone once answered. */
export function FeltEasier({ workout, onSave }: Props) {
  const [failed, setFailed] = useState(false);
  const [answer, setAnswer] = useState<Easier | null>(null);
  // The answer stays in sight; on the next visit the question is not there.
  if (!workout.easier_than_usual || (workout.felt_easier !== null && answer === null)) return null;
  return (
    <div className="card">
      <p>{t('summary.easier')}</p>
      <Chips
        name={t('summary.easier')}
        values={ANSWERS}
        selected={answer}
        label={(value) => t(ANSWER_KEYS[value])}
        onSelect={(value) => {
          setAnswer(value);
          onSave({ felt_easier: value }).then(
            () => setFailed(false),
            () => setFailed(true),
          );
        }}
      />
      <small>{t('summary.easierHint')}</small>
      {failed && <p className="error">{t('notSaved')}</p>}
    </div>
  );
}

/** The note to the whole workout, saved when the field is left. */
export function WorkoutNote({ workout, onSave }: Props) {
  const [note, setNote] = useState<string>();
  const [failed, setFailed] = useState(false);
  const save = () => {
    const next = note?.trim() || null;
    if (note === undefined || next === workout.note) return;
    onSave({ note: next }).then(
      () => setFailed(false),
      () => setFailed(true),
    );
  };
  return (
    <>
      <label>
        {t('workout.note')}
        <textarea
          value={note ?? workout.note ?? ''}
          rows={2}
          maxLength={500}
          onChange={(event) => setNote(event.target.value)}
          onBlur={save}
        />
      </label>
      {failed && <p className="error">{t('notSaved')}</p>}
    </>
  );
}
