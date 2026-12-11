import { useCallback, useState, type FormEvent } from 'react';

import {
  ApiError,
  deleteExercise,
  getExercise,
  saveExerciseSettings,
  type Exercise,
  type History,
  type WeightType,
} from '../api/client';
import { Cup, LoadError, Skeleton } from '../components';
import { confirm } from '../telegram';
import { formatDate, formatSet, formatWeight, today } from '../format';
import { options, t, type TranslationKey } from '../i18n';
import { useLoad } from '../useLoad';
import { PlateauSheet } from './Plateau';
import { SuggestionBlock } from './SuggestionBlock';
import { TrendChart } from './Trend';

interface Props {
  id: number;
  version: number;
  onEdit: (exercise: Exercise) => void;
  onDeleted: () => void;
  onHistory: () => void;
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
    <form className="card" onSubmit={submit} onChange={() => setStatus('idle')}>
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
      <p className="hint">
        {settings.rest_seconds === null
          ? t('card.restDefault', { count: `${defaults.rest_seconds}` })
          : t('card.restOwn', { count: `${settings.rest_seconds}` })}
      </p>
      <label>
        {t('form.weightType')}
        <select
          value={weightType}
          onChange={(event) => setWeightType(event.target.value as WeightType)}
        >
          {options<WeightType>('weightType').map((value) => (
            <option key={value} value={value}>
              {t(`weightType.${value}`)}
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

function Progress({ exercise, onChanged }: { exercise: Exercise; onChanged: () => void }) {
  const [open, setOpen] = useState(false);
  const [stuck, setStuck] = useState(false);
  const { working_weight: working, best_weight: best, best_estimate: estimate } = exercise;
  return (
    <section className="card">
      {working !== null && (
        <p>
          {t('card.working')}: <strong>{formatWeight(working)}</strong>
        </p>
      )}
      {best && (
        <p className="record-line">
          <Cup color="gold" />
          <span>
            {t('card.best')}: {formatWeight(best.weight)} × {best.reps}
            <small> · {formatDate(best.performed_on)}</small>
          </span>
        </p>
      )}
      {estimate?.estimate != null && (
        <p className="record-line">
          <Cup color="gold" />
          <span>
            {t('card.estimate')}: {formatWeight(estimate.estimate)}
            <small>
              {' '}
              · {formatWeight(estimate.weight)} × {estimate.reps}
            </small>
          </span>
        </p>
      )}
      <p>
        {t('card.status')}:{' '}
        <span className={`status ${exercise.status}`}>{t(`status.${exercise.status}`)}</span>
      </p>
      {exercise.status_history.length > 1 && (
        <button type="button" className="link" aria-expanded={open} onClick={() => setOpen(!open)}>
          {t('hint.why')}
        </button>
      )}
      {open && (
        <>
          <p className="hint">{t('status.judged')}</p>
          {exercise.status_history.map((entry) => (
            <p key={entry.performed_on} className="hint">
              {formatDate(entry.performed_on)}: {entry.sets.map(formatSet).join(', ')}
            </p>
          ))}
        </>
      )}
      {exercise.trend && <TrendChart trend={exercise.trend} />}
      {exercise.status === 'plateau' && (
        <button
          type="button"
          className="secondary"
          aria-haspopup="dialog"
          onClick={() => setStuck(true)}
        >
          {t('plateau.try')}
        </button>
      )}
      {stuck && (
        <PlateauSheet
          exerciseId={exercise.id}
          onClose={() => setStuck(false)}
          onChanged={onChanged}
        />
      )}
    </section>
  );
}

/** One workout of the exercise: its date, sets, cups and notes. */
export function HistoryEntry({ entry }: { entry: History }) {
  return (
    <>
      <p>
        <small>{formatDate(entry.performed_on)}</small>
      </p>
      <p>
        {entry.sets.map(formatSet).join(', ')}
        {entry.sets.some((set) => set.record === 'gold') && <Cup color="gold" />}
        {entry.sets.some((set) => set.record === 'blue') && <Cup color="blue" />}
      </p>
      {entry.sets.some((set) => set.note) && (
        <p className="hint">
          {entry.sets.flatMap((set) => (set.note ? [set.note] : [])).join(' · ')}
        </p>
      )}
    </>
  );
}

/** The card shows the latest few; all of them are one tap away. */
const RECENT = 3;

function Recent({ history, onAll }: { history: History[]; onAll: () => void }) {
  return (
    <>
      <h2 className="label">{t('card.history')}</h2>
      {history.slice(0, RECENT).map((entry) => (
        <div key={entry.performed_on}>
          <HistoryEntry entry={entry} />
        </div>
      ))}
      <button type="button" className="secondary" onClick={onAll}>
        {t('card.allHistory', { count: `${history.length}` })}
      </button>
    </>
  );
}

export function ExerciseCard({ id, version, onEdit, onDeleted, onHistory }: Props) {
  const load = useCallback(() => {
    void version;
    return getExercise(id, today());
  }, [id, version]);
  const { data: exercise, error, reload } = useLoad(load);
  const [deleteProblem, setDeleteProblem] = useState<TranslationKey>();

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!exercise) return <Skeleton />;

  const remove = async () => {
    if (!(await confirm(t('card.deleteConfirm')))) return;
    deleteExercise(exercise.id).then(onDeleted, (reason: unknown) => {
      const inUse = reason instanceof ApiError && reason.status === 409;
      setDeleteProblem(inUse ? 'card.inUse' : 'notSaved');
    });
  };
  const muscles = (values: Exercise['primary_muscles']) =>
    values.map((value) => t(`muscle.${value}`)).join(', ');

  return (
    <>
      <h1>{exercise.name}</h1>
      <p className="hint">
        {[
          t(`equipment.${exercise.equipment}`),
          muscles([...exercise.primary_muscles, ...exercise.secondary_muscles]).toLowerCase(),
        ]
          .filter(Boolean)
          .join(' · ')}
      </p>
      <SuggestionBlock suggestion={exercise.suggestion} history={exercise.history.slice(0, 3)} />
      {exercise.history.length > 0 && <Progress exercise={exercise} onChanged={reload} />}
      {exercise.history.length > 0 && <Recent history={exercise.history} onAll={onHistory} />}
      <details className="card">
        <summary>{t(exercise.images.length ? 'card.techniquePhoto' : 'card.technique')}</summary>
        {exercise.name_en && <p className="hint">{exercise.name_en}</p>}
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
        {exercise.images.length > 0 && (
          <div className="row">
            {exercise.images.map((url) => (
              <img key={url} className="photo" src={url} alt="" />
            ))}
          </div>
        )}
        {exercise.technique.length > 0 && (
          <ul className="technique">
            {exercise.technique.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        )}
      </details>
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
          {deleteProblem && <p className="error">{t(deleteProblem)}</p>}
        </>
      )}
    </>
  );
}
