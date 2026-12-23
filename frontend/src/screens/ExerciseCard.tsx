import { stepFromDisplay } from '../units';
import { useCallback, useState, type FormEvent } from 'react';

import {
  ApiError,
  deleteExercise,
  getExercise,
  getCoachSettings,
  saveExerciseSettings,
  type Exercise,
  type History,
  type WeightType,
} from '../api/client';
import { Cup, LoadError, Skeleton } from '../components';
import { NoteMark } from '../NoteMark';
import { RecordMark } from '../RecordMark';
import { confirm } from '../telegram';
import {
  formatDate,
  formatStatus,
  formatTimedSet,
  formatWeight,
  weightText,
  today,
  type RecordKind,
} from '../format';
import { options, t, type TranslationKey } from '../i18n';
import { useLoad } from '../useLoad';
import { SuggestionBlock } from './SuggestionBlock';
import { WhySheet } from './Why';
import { Technique } from './Technique';
import { ExerciseVideo, useHasVideo } from '../animations/ExerciseVideo';
import { Icon } from '../icons';

interface Props {
  id: number;
  version: number;
  /** Without a handler the button is not shown (a card read before the first workout). */
  onEdit?: (exercise: Exercise) => void;
  onDeleted: () => void;
  onHistory?: () => void;
  /** The settings are stored: the screen is done. */
  onSaved: () => void;
  /** Only what the exercise is: the animation, the muscles and the technique (a program being read). */
  preview?: boolean;
}

function toNumber(value: string): number | null {
  return value.trim() === '' ? null : Number(value.replace(',', '.'));
}

function Settings({ exercise, onSaved }: { exercise: Exercise; onSaved: () => void }) {
  const { settings, defaults } = exercise;
  const [step, setStep] = useState(settings.step == null ? '' : weightText(settings.step));
  const [rest, setRest] = useState(settings.rest_seconds?.toString() ?? '');
  const [weightType, setWeightType] = useState<WeightType>(
    settings.weight_type ?? defaults.weight_type,
  );
  const [note, setNote] = useState(settings.note ?? '');
  const [lastSetRest, setLastSetRest] = useState(
    settings.last_set_rest == null ? 'default' : settings.last_set_rest ? 'on' : 'off',
  );
  const [status, setStatus] = useState<'idle' | 'saving' | 'saved' | 'failed'>('idle');
  const [even, setEven] = useState(settings.even_targets !== false);
  // Offered only where the trial of even targets is on.
  const loadCoach = useCallback(() => getCoachSettings(), []);
  const coach = useLoad(loadCoach).data;
  const trial = coach?.even_targets === true && exercise.record_type === 'weighted';
  // Without weight there is no step and no kind of weight to choose.
  const weighted = exercise.record_type === 'weighted';

  const submit = (event: FormEvent) => {
    event.preventDefault();
    setStatus('saving');
    saveExerciseSettings(exercise.id, {
      step: toNumber(step) === null ? null : stepFromDisplay(toNumber(step)!),
      rest_seconds: toNumber(rest),
      weight_type: weightType === defaults.weight_type ? null : weightType,
      note: note.trim() || null,
      last_set_rest: lastSetRest === 'default' ? null : lastSetRest === 'on',
      ...(trial ? { even_targets: even } : {}),
    }).then(
      () => {
        setStatus('saved');
        onSaved();
      },
      () => setStatus('failed'),
    );
  };

  return (
    <details className="card">
      <summary>{t('card.settings')}</summary>
      <form className="stack" onSubmit={submit} onChange={() => setStatus('idle')}>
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
          {weighted && (
            <label>
              {t('card.step')}
              <input
                inputMode="decimal"
                value={step}
                placeholder={weightText(defaults.step)}
                onChange={(event) => setStep(event.target.value)}
              />
            </label>
          )}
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
        {weighted && (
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
        )}
        {weighted && (
          <label>
            {t('card.lastSetRest')}
            <select value={lastSetRest} onChange={(event) => setLastSetRest(event.target.value)}>
              <option value="default">{t('card.lastSetRest.default')}</option>
              <option value="on">{t('card.lastSetRest.on')}</option>
              <option value="off">{t('card.lastSetRest.off')}</option>
            </select>
          </label>
        )}
        {trial && (
          <label className="check">
            <input
              type="checkbox"
              checked={even}
              onChange={(event) => setEven(event.target.checked)}
            />
            <span>
              {t('even.setting')}
              <small>{t('even.settingHint')}</small>
            </span>
          </label>
        )}
        {status === 'failed' && <p className="error">{t('notSaved')}</p>}
        <button type="submit" disabled={status === 'saving'}>
          {status === 'saved' ? t('saved') : t('save')}
        </button>
      </form>
    </details>
  );
}

/** Where the exercise stands, right under its name; the chip opens the reasons. */
function Standing({ exercise, onChanged }: { exercise: Exercise; onChanged: () => void }) {
  const [why, setWhy] = useState(false);
  return (
    <>
      <button
        type="button"
        className={`status ${exercise.status}`}
        aria-haspopup="dialog"
        onClick={() => setWhy(true)}
      >
        {formatStatus(exercise.status, exercise.status_since)} · {t('why.open')}
        <Icon name="chevronRight" />
      </button>
      {why && (
        <WhySheet exerciseId={exercise.id} onClose={() => setWhy(false)} onChanged={onChanged} />
      )}
    </>
  );
}

function Progress({ exercise }: { exercise: Exercise }) {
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
            <small className="meta line">{formatDate(best.performed_on)}</small>
          </span>
        </p>
      )}
      {estimate?.estimate != null && (
        <p className="record-line">
          <Cup color="gold" />
          <span>
            {t('card.estimate')}: {formatWeight(estimate.estimate)}
            <small className="meta line">
              {t('card.estimateFrom', {
                set: `${formatWeight(estimate.weight)} × ${estimate.reps}`,
              })}
            </small>
          </span>
        </p>
      )}
    </section>
  );
}

/** One workout of the exercise: its date, sets, cups and notes. */
export function HistoryEntry({
  entry,
  caption,
  kind = 'weighted',
}: {
  entry: History;
  caption?: string;
  kind?: RecordKind;
}) {
  return (
    <>
      <p>
        <small>
          {caption && `${caption} · `}
          {formatDate(entry.performed_on)}
          {entry.light_week && ` · ${t('lightWeek.mark')}`}
        </small>
      </p>
      <ul className="done-sets">
        {entry.sets.map((set, i) => (
          <li key={i}>
            <span>
              {kind === 'weighted'
                ? `${formatWeight(set.weight)} × ${set.reps}`
                : formatTimedSet(set, kind)}
              {set.type !== 'work' && <small className="meta"> {t(`set.${set.type}`)}</small>}
            </span>
            {set.note && <NoteMark note={set.note} />}
            {set.record && <RecordMark record={set.record} set={set} />}
          </li>
        ))}
      </ul>
    </>
  );
}

/** The card shows the latest workout; the button for all of them is at the top. */
function Recent({ history, kind }: { history: History[]; kind: RecordKind }) {
  return (
    <>
      <div className="card">
        <HistoryEntry entry={history[0]} caption={t('card.history')} kind={kind} />
      </div>
    </>
  );
}

export function ExerciseCard({
  id,
  version,
  onEdit,
  onDeleted,
  onHistory,
  onSaved,
  preview = false,
}: Props) {
  const load = useCallback(() => {
    void version;
    return getExercise(id, today());
  }, [id, version]);
  const { data: exercise, error, reload } = useLoad(load);
  const [deleteProblem, setDeleteProblem] = useState<TranslationKey>();
  const hasVideo = useHasVideo(exercise?.slug ?? null);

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
      {!preview && exercise.record_type === 'weighted' && exercise.history.length > 0 && (
        <Standing exercise={exercise} onChanged={reload} />
      )}
      {!preview && exercise.history.length > 0 && onHistory && (
        <button type="button" className="secondary" onClick={onHistory}>
          {t('card.allHistory', { count: `${exercise.history.length}` })}
        </button>
      )}
      {hasVideo && exercise.slug !== null && <ExerciseVideo slug={exercise.slug} />}
      {!hasVideo && exercise.images.length > 0 && (
        <div className="row">
          {exercise.images.map((url) => (
            <img key={url} className="photo" src={url} alt="" />
          ))}
        </div>
      )}
      <Technique
        steps={exercise.technique}
        mistakes={exercise.technique_mistakes}
        tips={exercise.technique_tips}
      />
      <section className="card">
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
        {exercise.name_en && <p className="hint">{exercise.name_en}</p>}
      </section>
      {!preview && (
        <>
          {exercise.record_type === 'weighted' && (
            <SuggestionBlock
              suggestion={exercise.suggestion}
              exerciseId={exercise.id}
              history={exercise.history}
              onClassic={onSaved}
            />
          )}
          {exercise.record_type === 'weighted' && exercise.history.length > 0 && (
            <Progress exercise={exercise} />
          )}
          {exercise.history.length > 0 && (
            <Recent history={exercise.history} kind={exercise.record_type} />
          )}
          <Settings key={JSON.stringify(exercise.settings)} exercise={exercise} onSaved={onSaved} />
        </>
      )}
      {!preview && exercise.is_custom && onEdit && (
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
