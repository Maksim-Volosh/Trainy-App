import { useCallback, useEffect, useState } from 'react';

import { searchExercises, type Equipment, type ExerciseSummary, type Muscle } from '../api/client';
import { LoadError, Sheet, Skeleton } from '../components';
import { options, t } from '../i18n';
import { Thumb } from '../animations/ExerciseVideo';
import { useLoad } from '../useLoad';

const SEARCH_DELAY_MS = 250;

interface Props {
  /** Changes when an exercise is created, edited or deleted. */
  version: number;
  onOpen: (exercise: ExerciseSummary) => void;
  /** Absent when the list is used to pick an exercise. */
  onCreate?: () => void;
}

type Group = 'chest' | 'back' | 'shoulders' | 'arms' | 'legs' | 'glutes' | 'abs';
type Quick = '' | 'cardio' | 'bodyweight' | Group;

const QUICK: Quick[] = [
  '',
  'cardio',
  'bodyweight',
  'chest',
  'back',
  'shoulders',
  'arms',
  'legs',
  'glutes',
  'abs',
];

// The same groups as in the choice of accents.
const GROUP_MUSCLES: Record<Group, Muscle[]> = {
  chest: ['chest'],
  back: ['lats', 'upper_back'],
  shoulders: ['front_delt', 'side_delt', 'rear_delt'],
  arms: ['biceps', 'triceps'],
  legs: ['quadriceps', 'hamstrings', 'adductors', 'calves'],
  glutes: ['glutes'],
  abs: ['abs'],
};

function matchesQuick(exercise: ExerciseSummary, quick: Quick): boolean {
  if (quick === '') return true;
  if (quick === 'cardio') return exercise.record_type === 'cardio';
  if (quick === 'bodyweight')
    return exercise.equipment === 'bodyweight' && exercise.record_type !== 'cardio';
  return exercise.primary_muscles.some((muscle) => GROUP_MUSCLES[quick].includes(muscle));
}

export function ExerciseList({ version, onOpen, onCreate }: Props) {
  const [text, setText] = useState('');
  const [query, setQuery] = useState('');
  const [quick, setQuick] = useState<Quick>('');
  const [equipment, setEquipment] = useState<Equipment | ''>('');
  const [kind, setKind] = useState<'' | 'compound' | 'isolation'>('');
  const [mine, setMine] = useState<'' | 'done' | 'new' | 'custom'>('');
  const [filters, setFilters] = useState(false);
  const active = [equipment, kind, mine].filter(Boolean).length;
  const reset = () => {
    setQuick('');
    setEquipment('');
    setKind('');
    setMine('');
  };

  useEffect(() => {
    const timer = setTimeout(() => setQuery(text.trim()), SEARCH_DELAY_MS);
    return () => clearTimeout(timer);
  }, [text]);

  const load = useCallback(() => {
    void version;
    return searchExercises(query, '', equipment);
  }, [query, equipment, version]);
  const { data, error, reload } = useLoad(load);

  const shown = (data ?? []).filter(
    (exercise) =>
      matchesQuick(exercise, quick) &&
      (kind === '' || exercise.is_compound === (kind === 'compound')) &&
      (mine === '' ||
        (mine === 'done' && exercise.is_done) ||
        (mine === 'new' && !exercise.is_done) ||
        (mine === 'custom' && exercise.is_custom)),
  );
  // Without a query the server puts the done exercises first.
  const hasDone = !query && !mine && shown.some((exercise) => exercise.is_done);
  const sections: { title?: string; items: ExerciseSummary[] }[] = hasDone
    ? [
        { title: t('list.done'), items: shown.filter((exercise) => exercise.is_done) },
        { title: t('list.other'), items: shown.filter((exercise) => !exercise.is_done) },
      ]
    : [{ items: shown }];

  return (
    <>
      <h1>{t(onCreate ? 'list.title' : 'pick.title')}</h1>
      <input
        data-coach="search"
        type="search"
        value={text}
        onChange={(event) => setText(event.target.value)}
        placeholder={t('list.searchHint')}
        aria-label={t('list.search')}
        autoComplete="off"
        spellCheck={false}
      />
      <div className="chips scroll" role="group" aria-label={t('list.quick')}>
        {QUICK.map((value) => (
          <button
            key={value || 'all'}
            type="button"
            className="chip"
            aria-pressed={quick === value}
            onClick={() => setQuick(value)}
          >
            {value ? t(`list.quick.${value}`) : t('list.allMuscles')}
          </button>
        ))}
      </div>
      <div className="row filter-bar">
        <button type="button" className="secondary" onClick={() => setFilters(true)}>
          {t('list.filters')}
          {active > 0 && <span className="count">{active}</span>}
        </button>
        {(active > 0 || quick) && (
          <button type="button" className="link" onClick={reset}>
            {t('list.reset')}
          </button>
        )}
      </div>
      {filters && (
        <Sheet title={t('list.filters')} onClose={() => setFilters(false)}>
          <h2>{t('list.equipment')}</h2>
          <div className="chips">
            {['' as const, ...options<Equipment>('equipment')].map((value) => (
              <button
                key={value || 'any'}
                type="button"
                className="chip"
                aria-pressed={equipment === value}
                onClick={() => setEquipment(value)}
              >
                {value ? t(`equipment.${value}`) : t('list.allEquipment')}
              </button>
            ))}
          </div>
          <h2>{t('list.kind')}</h2>
          <div className="chips">
            {(['', 'compound', 'isolation'] as const).map((value) => (
              <button
                key={value || 'any'}
                type="button"
                className="chip"
                aria-pressed={kind === value}
                onClick={() => setKind(value)}
              >
                {t(`list.kind.${value || 'any'}`)}
              </button>
            ))}
          </div>
          <h2>{t('list.mine')}</h2>
          <div className="chips">
            {(['', 'done', 'new', 'custom'] as const).map((value) => (
              <button
                key={value || 'any'}
                type="button"
                className="chip"
                aria-pressed={mine === value}
                onClick={() => setMine(value)}
              >
                {t(`list.mine.${value || 'any'}`)}
              </button>
            ))}
          </div>
          <button type="button" onClick={() => setFilters(false)}>
            {t('list.show', { count: `${shown.length}` })}
          </button>
        </Sheet>
      )}

      {error !== undefined && <LoadError onRetry={reload} />}
      {error === undefined && data === undefined && <Skeleton />}
      {data !== undefined && shown.length === 0 && <p className="hint">{t('list.empty')}</p>}
      {sections.map(({ title, items }) => (
        <section key={title ?? 'all'}>
          {title && items.length > 0 && <h2>{title}</h2>}
          <ul className="list">
            {items.map((exercise) => (
              <li key={exercise.id}>
                <button type="button" className="item" onClick={() => onOpen(exercise)}>
                  <Thumb slug={exercise.slug ?? null} image={exercise.image} />
                  <span>
                    {exercise.name}
                    <small>
                      {[
                        ...exercise.primary_muscles.map((value) => t(`muscle.${value}`)),
                        t(`equipment.${exercise.equipment}`),
                        ...(exercise.is_custom ? [t('list.custom')] : []),
                      ].join(' · ')}
                    </small>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      ))}

      {onCreate && (
        <button type="button" className="bottom" onClick={onCreate}>
          {t('list.create')}
        </button>
      )}
    </>
  );
}
