import { useCallback, useEffect, useState, type ChangeEvent } from 'react';

import {
  ApiError,
  applyImport,
  getPendingImport,
  searchExercises,
  uploadImport,
  type ExerciseSummary,
  type ImportPreview,
  type ImportReport,
} from '../api/client';
import { LoadError, Sheet, Skeleton } from '../components';
import { Thumb } from '../animations/ExerciseVideo';
import { Icon } from '../icons';
import { formatDate } from '../format';
import { t, type TranslationKey } from '../i18n';
import { useLoad } from '../useLoad';

/** Choose the exercise for a name of the file: the search, the closest ones, or an own one. */
function Picker(props: {
  name: string;
  current: number | null;
  onPick: (exerciseId: number | null) => void;
  onClose: () => void;
}) {
  const [query, setQuery] = useState('');
  const [settled, setSettled] = useState('');
  // The search waits for the typing to pause.
  useEffect(() => {
    const timer = setTimeout(() => setSettled(query.trim()), 250);
    return () => clearTimeout(timer);
  }, [query]);
  // Until something is typed, the closest ones to the name from the file.
  const wanted = settled || props.name;
  const load = useCallback(() => searchExercises(wanted, '', ''), [wanted]);
  const { data } = useLoad(load);
  return (
    <Sheet title={props.name} onClose={props.onClose}>
      <input
        type="search"
        value={query}
        placeholder={t('import.search')}
        aria-label={t('import.search')}
        onChange={(event) => setQuery(event.target.value)}
      />
      <p className="hint">{t(settled ? 'import.found.search' : 'import.similar')}</p>
      <ul className="list">
        {(data ?? []).slice(0, 12).map((exercise) => (
          <li key={exercise.id}>
            <button
              type="button"
              className="item"
              aria-pressed={props.current === exercise.id}
              onClick={() => props.onPick(exercise.id)}
            >
              <Thumb slug={exercise.slug ?? null} image={exercise.image} />
              <span>{exercise.name}</span>
              {props.current === exercise.id && <Icon name="check" />}
            </button>
          </li>
        ))}
      </ul>
      <button type="button" className="secondary" onClick={() => props.onPick(null)}>
        {t('import.create')}
      </button>
    </Sheet>
  );
}

function Mapping(props: {
  preview: ImportPreview;
  library: ExerciseSummary[];
  onDone: (report: ImportReport) => void;
}) {
  const { preview, library } = props;
  // Null stands for "create my own".
  const [choices, setChoices] = useState<Record<string, number | null>>(() =>
    Object.fromEntries(preview.matches.map((match) => [match.name, match.exercise_id])),
  );
  const [editing, setEditing] = useState<string>();
  const [status, setStatus] = useState<'idle' | 'applying' | 'failed'>('idle');
  const byId = new Map(library.map((exercise) => [exercise.id, exercise]));

  const apply = () => {
    setStatus('applying');
    const chosen = preview.matches.map((match) => ({
      name: match.name,
      exercise_id: choices[match.name],
    }));
    applyImport(preview.id, chosen).then(props.onDone, () => setStatus('failed'));
  };

  const doubtful = preview.matches.filter((match) => match.confidence !== 'exact');
  const sure = preview.matches.filter((match) => match.confidence === 'exact');

  const row = (match: ImportPreview['matches'][number]) => {
    const chosen = choices[match.name];
    const exercise = chosen === null ? undefined : byId.get(chosen);
    const note =
      match.confidence === 'guess'
        ? t('import.guess')
        : match.confidence === 'none'
          ? t('import.new')
          : null;
    return (
      <li key={match.name}>
        <button
          type="button"
          className="card plan-row with-thumb"
          onClick={() => setEditing(match.name)}
        >
          <Thumb slug={exercise?.slug ?? null} image={exercise?.image ?? null} />
          <span className="plan-text">
            <span>{exercise ? exercise.name : t('import.createOwn')}</span>
            <small>
              {match.name} · {t('import.sets', { count: `${match.sets}` })}
              {note && ` · ${note}`}
            </small>
          </span>
        </button>
      </li>
    );
  };

  return (
    <>
      <p>{t('import.found', { workouts: `${preview.workouts}`, sets: `${preview.sets}` })}</p>
      <p className="hint">
        {t('import.period', {
          first: formatDate(preview.first_day),
          last: formatDate(preview.last_day),
        })}
        {' · '}
        {spanText(preview.first_day, preview.last_day)}
      </p>
      {preview.skipped_lines > 0 && (
        <p className="hint">{t('import.skipped', { count: `${preview.skipped_lines}` })}</p>
      )}
      {doubtful.length > 0 && (
        <>
          <h2>{t('import.check', { count: `${doubtful.length}` })}</h2>
          <p className="hint">{t('import.checkHint')}</p>
          <ul className="list stack">{doubtful.map(row)}</ul>
        </>
      )}
      {sure.length > 0 && (
        <details className="card">
          <summary>
            {t('import.sure', {
              count: `${sure.length}`,
              total: `${sure.length + doubtful.length}`,
            })}
          </summary>
          <ul className="list stack">{sure.map(row)}</ul>
        </details>
      )}
      {status === 'failed' && <p className="error">{t('notSaved')}</p>}
      <button type="button" className="bottom" onClick={apply} disabled={status === 'applying'}>
        {t(status === 'applying' ? 'import.applying' : 'import.apply')}
      </button>
      {editing !== undefined && (
        <Picker
          name={editing}
          current={choices[editing]}
          onPick={(exerciseId) => {
            setChoices({ ...choices, [editing]: exerciseId });
            setEditing(undefined);
          }}
          onClose={() => setEditing(undefined)}
        />
      )}
    </>
  );
}

function Report({ report }: { report: ImportReport }) {
  const lines: [TranslationKey, number][] = [
    ['import.addedWorkouts', report.added_workouts],
    ['import.addedSets', report.added_sets],
    ['import.duplicates', report.duplicate_sets],
    ['import.created', report.created_exercises],
  ];
  return (
    <>
      <h2>{t('import.done')}</h2>
      {lines.map(([key, count]) => (
        <p key={key}>{t(key, { count: `${count}` })}</p>
      ))}
    </>
  );
}

/** How long the history is, in the largest whole unit: "≈ 13 мес.", "≈ 5 нед.", "9 дн.". */
function spanText(first: string, last: string): string {
  const days = Math.max(1, Math.round((Date.parse(last) - Date.parse(first)) / 86_400_000) + 1);
  if (days >= 60) return t('import.spanMonths', { count: `${Math.round(days / 30.4)}` });
  if (days >= 14) return t('import.spanWeeks', { count: `${Math.round(days / 7)}` });
  return t('import.spanDays', { count: `${days}` });
}

export function ImportScreen({ onImported }: { onImported: (report: ImportReport) => void }) {
  const load = useCallback(
    () => Promise.all([getPendingImport(), searchExercises('', '', '')]),
    [],
  );
  const { data, error, reload } = useLoad(load);
  const [uploaded, setUploaded] = useState<ImportPreview>();
  const [report, setReport] = useState<ImportReport>();
  const [upload, setUpload] = useState<'idle' | 'reading' | TranslationKey>('idle');

  const choose = async (event: ChangeEvent<HTMLInputElement>) => {
    const input = event.target;
    const file = input.files?.[0];
    if (!file) return;
    setUpload('reading');
    try {
      setUploaded(await uploadImport(file.name, await file.text()));
      setReport(undefined);
      setUpload('idle');
    } catch (reason) {
      const rejected = reason instanceof ApiError && reason.status === 422;
      setUpload(rejected ? 'import.badFile' : 'notSaved');
    }
    // Lets the same file be chosen again.
    input.value = '';
  };

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  const [pending, library] = data;
  const preview = uploaded ?? pending;

  return (
    <>
      <h1>{t('import.title')}</h1>
      {report ? (
        <Report report={report} />
      ) : (
        <>
          <p className="hint">{t('import.intro')}</p>
          <label className="dropzone">
            <span className="dropzone-icon">
              <Icon name="upload" />
            </span>
            <strong>{t('import.choose')}</strong>
            <small>{t('import.chooseHint')}</small>
            <input
              type="file"
              className="sr-only"
              accept=".csv,text/*"
              onChange={(event) => void choose(event)}
            />
          </label>
          {upload === 'reading' && <p className="hint">{t('import.reading')}</p>}
          {upload !== 'idle' && upload !== 'reading' && <p className="error">{t(upload)}</p>}
          {preview && (
            <Mapping
              key={preview.id}
              preview={preview}
              library={library}
              onDone={(result) => {
                setReport(result);
                onImported(result);
              }}
            />
          )}
        </>
      )}
    </>
  );
}
