import { useCallback, useState, type FormEvent } from 'react';

import {
  deleteExercise,
  getExercise,
  saveExerciseSettings,
  type Exercise,
  type WeightType,
} from '../api/client';
import { LoadError, Skeleton } from '../components';
import { options, t } from '../i18n';
import { useLoad } from '../useLoad';

interface Props {
  id: number;
  version: number;
  onEdit: (exercise: Exercise) => void;
  onDeleted: () => void;
}

function confirmDelete(): Promise<boolean> {
  const app = window.Telegram?.WebApp;
  if (app?.initData && app.isVersionAtLeast('6.2')) {
    return new Promise((resolve) => app.showConfirm(t('card.deleteConfirm'), resolve));
  }
  return Promise.resolve(window.confirm(t('card.deleteConfirm')));
}

function toNumber(value: string): number | null {
  return value.trim() === '' ? null : Number(value.replace(',', '.'));
}

function Settings({ exercise }: { exercise: Exercise }) {
  const { settings, defaults } = exercise;
  const [step, setStep] = useState(settings.step?.toString() ?? '');
  const [rest, setRest] = useState(settings.rest_seconds?.toString() ?? '');
  const [weightType, setWeightType] = useState<WeightType>(
    settings.weight_type ?? defaults.weight_type,
  );
  const [note, setNote] = useState(settings.note ?? '');
  const [status, setStatus] = useState<'idle' | 'saving' | 'saved' | 'failed'>('idle');

  const submit = (event: FormEvent) => {
    event.preventDefault();
    setStatus('saving');
    saveExerciseSettings(exercise.id, {
      step: toNumber(step),
      rest_seconds: toNumber(rest),
      weight_type: weightType === defaults.weight_type ? null : weightType,
      note: note.trim() || null,
    }).then(
      () => setStatus('saved'),
      () => setStatus('failed'),
    );
  };

  return (
    <form className="stack" onSubmit={submit} onChange={() => setStatus('idle')}>
      <h2>{t('card.settings')}</h2>
      <label>
        {t('card.note')}
        <textarea
          value={note}
          maxLength={500}
          rows={2}
          placeholder={t('card.noteHint')}
          onChange={(event) => setNote(event.target.value)}
        />
      </label>
      <div className="row">
        <label>
          {t('card.step')}
          <input
            inputMode="decimal"
            value={step}
            placeholder={defaults.step.toString()}
            onChange={(event) => setStep(event.target.value)}
          />
        </label>
        <label>
          {t('card.rest')}
          <input
            inputMode="numeric"
            value={rest}
            placeholder={defaults.rest_seconds.toString()}
            onChange={(event) => setRest(event.target.value)}
          />
        </label>
      </div>
      <label>
        {t('form.weightType')}
        <select
          value={weightType}
          onChange={(event) => setWeightType(event.target.value as WeightType)}
        >
          {options<WeightType>('weight').map((value) => (
            <option key={value} value={value}>
              {t(`weight.${value}`)}
            </option>
          ))}
        </select>
      </label>
      {status === 'failed' && <p className="error">{t('notSaved')}</p>}
      <button type="submit" disabled={status === 'saving'}>
        {status === 'saved' ? t('saved') : t('save')}
      </button>
    </form>
  );
}

export function ExerciseCard({ id, version, onEdit, onDeleted }: Props) {
  const load = useCallback(() => {
    void version;
    return getExercise(id);
  }, [id, version]);
  const { data: exercise, error, reload } = useLoad(load);
  const [deleteFailed, setDeleteFailed] = useState(false);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!exercise) return <Skeleton />;

  const remove = async () => {
    if (!(await confirmDelete())) return;
    deleteExercise(exercise.id).then(onDeleted, () => setDeleteFailed(true));
  };
  const muscles = (values: Exercise['primary_muscles']) =>
    values.map((value) => t(`muscle.${value}`)).join(', ');

  return (
    <>
      <h1>{exercise.name}</h1>
      <p className="hint">
        {[exercise.name_en, t(`equipment.${exercise.equipment}`)].filter(Boolean).join(' · ')}
      </p>
      {exercise.images.length > 0 && (
        <div className="row">
          {exercise.images.map((url) => (
            <img key={url} className="photo" src={url} alt="" />
          ))}
        </div>
      )}
      {exercise.primary_muscles.length > 0 && (
        <p>
          {t('card.primary')}: {muscles(exercise.primary_muscles)}
        </p>
      )}
      {exercise.secondary_muscles.length > 0 && (
        <p>
          {t('card.secondary')}: {muscles(exercise.secondary_muscles)}
        </p>
      )}
      {exercise.technique.length > 0 && (
        <>
          <h2>{t('card.technique')}</h2>
          <ul className="technique">
            {exercise.technique.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </>
      )}
      <Settings key={JSON.stringify(exercise.settings)} exercise={exercise} />
      {exercise.is_custom && (
        <>
          <div className="row">
            <button type="button" className="secondary" onClick={() => onEdit(exercise)}>
              {t('card.edit')}
            </button>
            <button type="button" className="secondary" onClick={() => void remove()}>
              {t('card.delete')}
            </button>
          </div>
          {deleteFailed && <p className="error">{t('notSaved')}</p>}
        </>
      )}
    </>
  );
}
