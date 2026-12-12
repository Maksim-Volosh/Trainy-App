import { useCallback, useState, type ChangeEvent } from 'react';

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
import { LoadError, Skeleton } from '../components';
import { formatDate } from '../format';
import { t, type TranslationKey } from '../i18n';
import { useLoad } from '../useLoad';

function Mapping(props: {
  preview: ImportPreview;
  library: ExerciseSummary[];
  onDone: (report: ImportReport) => void;
}) {
  const { preview, library } = props;
  // An empty string stands for "create my own".
  const [choices, setChoices] = useState<Record<string, string>>(() =>
    Object.fromEntries(
      preview.matches.map((match) => [match.name, match.exercise_id?.toString() ?? '']),
    ),
  );
  const [status, setStatus] = useState<'idle' | 'applying' | 'failed'>('idle');

  const apply = () => {
    setStatus('applying');
    const chosen = preview.matches.map((match) => ({
      name: match.name,
      exercise_id: choices[match.name] ? Number(choices[match.name]) : null,
    }));
    applyImport(preview.id, chosen).then(props.onDone, () => setStatus('failed'));
  };

  // Doubtful names first: they are the ones to check.
  const matches = [...preview.matches].sort(
    (a, b) => Number(a.confidence === 'exact') - Number(b.confidence === 'exact'),
  );
  const sorted = [...library].sort((a, b) => a.name.localeCompare(b.name, 'ru'));

  return (
    <>
      <p>{t('import.found', { workouts: `${preview.workouts}`, sets: `${preview.sets}` })}</p>
      <p className="hint">
        {t('import.period', {
          first: formatDate(preview.first_day),
          last: formatDate(preview.last_day),
        })}
      </p>
      {preview.skipped_lines > 0 && (
        <p className="hint">{t('import.skipped', { count: `${preview.skipped_lines}` })}</p>
      )}
      <h2>{t('import.mapping')}</h2>
      {matches.map((match) => (
        <label key={match.name}>
          <span>
            {match.name}{' '}
            <small>
              · {t('import.sets', { count: `${match.sets}` })}
              {match.confidence === 'guess' && ` · ${t('import.guess')}`}
              {match.confidence === 'none' && ` · ${t('import.new')}`}
            </small>
          </span>
          <select
            value={choices[match.name]}
            onChange={(event) => setChoices({ ...choices, [match.name]: event.target.value })}
          >
            <option value="">{t('import.create')}</option>
            {sorted.map((exercise) => (
              <option key={exercise.id} value={exercise.id}>
                {exercise.name}
              </option>
            ))}
          </select>
        </label>
      ))}
      {status === 'failed' && <p className="error">{t('notSaved')}</p>}
      <button type="button" className="bottom" onClick={apply} disabled={status === 'applying'}>
        {t(status === 'applying' ? 'import.applying' : 'import.apply')}
      </button>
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
          <label>
            {t('import.choose')}
            <input type="file" accept=".csv,text/*" onChange={(event) => void choose(event)} />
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
