import { useCallback, useEffect, useState } from 'react';

import { searchExercises, type Equipment, type ExerciseSummary, type Muscle } from '../api/client';
import { LoadError, Skeleton } from '../components';
import { options, t } from '../i18n';
import { useLoad } from '../useLoad';

const SEARCH_DELAY_MS = 250;

interface Props {
  /** Changes when an exercise is created, edited or deleted. */
  version: number;
  onOpen: (exercise: ExerciseSummary) => void;
  /** Absent when the list is used to pick an exercise. */
  onCreate?: () => void;
}

export function ExerciseList({ version, onOpen, onCreate }: Props) {
  const [text, setText] = useState('');
  const [query, setQuery] = useState('');
  const [muscle, setMuscle] = useState<Muscle | ''>('');
  const [equipment, setEquipment] = useState<Equipment | ''>('');

  useEffect(() => {
    const timer = setTimeout(() => setQuery(text.trim()), SEARCH_DELAY_MS);
    return () => clearTimeout(timer);
  }, [text]);

  const load = useCallback(() => {
    void version;
    return searchExercises(query, muscle, equipment);
  }, [query, muscle, equipment, version]);
  const { data, error, reload } = useLoad(load);

  // Without a query the server puts the done exercises first.
  const hasDone = !query && data?.some((exercise) => exercise.is_done);
  const sections: { title?: string; items: ExerciseSummary[] }[] = hasDone
    ? [
        { title: t('list.done'), items: data!.filter((exercise) => exercise.is_done) },
        { title: t('list.other'), items: data!.filter((exercise) => !exercise.is_done) },
      ]
    : [{ items: data ?? [] }];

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
      <div className="row">
        <select
          value={muscle}
          onChange={(event) => setMuscle(event.target.value as Muscle | '')}
          aria-label={t('list.muscle')}
        >
          <option value="">{t('list.allMuscles')}</option>
          {options<Muscle>('muscle').map((value) => (
            <option key={value} value={value}>
              {t(`muscle.${value}`)}
            </option>
          ))}
        </select>
        <select
          value={equipment}
          onChange={(event) => setEquipment(event.target.value as Equipment | '')}
          aria-label={t('list.equipment')}
        >
          <option value="">{t('list.allEquipment')}</option>
          {options<Equipment>('equipment').map((value) => (
            <option key={value} value={value}>
              {t(`equipment.${value}`)}
            </option>
          ))}
        </select>
      </div>

      {error !== undefined && <LoadError onRetry={reload} />}
      {error === undefined && data === undefined && <Skeleton />}
      {data?.length === 0 && <p className="hint">{t('list.empty')}</p>}
      {sections.map(({ title, items }) => (
        <section key={title ?? 'all'}>
          {title && items.length > 0 && <h2>{title}</h2>}
          <ul className="list">
            {items.map((exercise) => (
              <li key={exercise.id}>
                <button type="button" className="item" onClick={() => onOpen(exercise)}>
                  {exercise.image ? (
                    <img src={exercise.image} alt="" loading="lazy" />
                  ) : (
                    <span className="thumb" />
                  )}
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
