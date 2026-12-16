import { useCallback, useState } from 'react';

import {
  getExercise,
  getProgram,
  listPrograms,
  saveProgram,
  searchExercises,
  type ExerciseSummary,
  type Program,
} from '../api/client';
import { LoadError, Skeleton } from '../components';
import { today } from '../format';
import { t } from '../i18n';
import { confirm } from '../telegram';
import { useLoad } from '../useLoad';
import { ArticleLink } from '../knowledge/ArticleLink';

type Planned = Program['days'][number]['exercises'][number];

const SIMILAR = 6;
const MOST_SETS = 10;

interface Props {
  exerciseId: number;
  onClose: () => void;
  onChanged?: () => void;
  /** Replacing for one workout only; absent where there is no workout to start. */
  onToday?: () => void;
  change: 'add_set' | 'replace';
}

/** The one change advised for an exercise that has not moved; it goes into the active program. */
export function PlateauOptions({
  exerciseId,
  onClose,
  onChanged,
  onToday,
  change: advised,
}: Props) {
  const [view, setView] = useState<'options' | 'where' | 'similar'>('options');
  const [similar, setSimilar] = useState<ExerciseSummary[]>();
  const [failed, setFailed] = useState(false);
  const load = useCallback(async () => {
    const [exercise, programs] = await Promise.all([
      getExercise(exerciseId, today()),
      listPrograms(),
    ]);
    const active = programs.find((p) => p.is_active);
    return { exercise, program: active ? await getProgram(active.id) : null };
  }, [exerciseId]);
  const { data, error, reload } = useLoad(load);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  const { exercise, program } = data;
  const planned = program?.days
    .flatMap((day) => day.exercises)
    .find((item) => item.exercise_id === exerciseId);

  const change = async (to: (item: Planned) => Partial<Planned>) => {
    if (!program || !(await confirm(t('plateau.confirm', { name: program.name })))) return;
    const days = program.days.map((day) => ({
      ...day,
      exercises: day.exercises.map((item) =>
        item.exercise_id === exerciseId ? { ...item, ...to(item) } : item,
      ),
    }));
    try {
      await saveProgram(program.id, { ...program, days });
    } catch {
      setFailed(true);
      return;
    }
    onChanged?.();
    onClose();
  };

  const findSimilar = () => {
    setView('similar');
    const taken = new Set(program?.days.flatMap((d) => d.exercises.map((e) => e.exercise_id)));
    searchExercises('', exercise.primary_muscles[0] ?? '', '').then(
      (found) => setSimilar(found.filter((e) => !taken.has(e.id)).slice(0, SIMILAR)),
      () => setFailed(true),
    );
  };

  return (
    <>
      {failed && <p className="error">{t('notSaved')}</p>}
      {view === 'options' && <ArticleLink id="plateau" />}
      {view === 'options' && advised === 'add_set' && (
        <>
          {!planned ? (
            <p className="hint">{t('plateau.noProgram')}</p>
          ) : (
            planned.sets < MOST_SETS && (
              <button
                type="button"
                className="choice"
                onClick={() =>
                  void change((item) => ({
                    sets: Math.min(item.sets + 1, MOST_SETS),
                    custom: true,
                  }))
                }
              >
                <strong>
                  {t('plateau.sets', { from: `${planned.sets}`, to: `${planned.sets + 1}` })}
                </strong>
                <small>{t('plateau.setsHint')}</small>
              </button>
            )
          )}
        </>
      )}
      {view === 'options' && advised === 'replace' && (planned || onToday) && (
        <button
          type="button"
          className="choice"
          onClick={() =>
            planned && onToday ? setView('where') : planned ? findSimilar() : onToday?.()
          }
        >
          <strong>{t('plateau.replace')}</strong>
          <small>{t('plateau.replaceHint')}</small>
        </button>
      )}
      {view === 'where' && (
        <>
          <button type="button" className="choice" onClick={onToday}>
            <strong>{t('plateau.onlyToday')}</strong>
          </button>
          <button type="button" className="choice" onClick={findSimilar}>
            <strong>{t('plateau.inProgram')}</strong>
          </button>
        </>
      )}
      {view === 'similar' &&
        (similar ? (
          <>
            {similar.length === 0 && <p className="hint">{t('plateau.none')}</p>}
            {similar.map((found) => (
              <button
                key={found.id}
                type="button"
                className="choice"
                onClick={() => void change(() => ({ exercise_id: found.id }))}
              >
                <strong>{found.name}</strong>
              </button>
            ))}
          </>
        ) : (
          !failed && <Skeleton />
        ))}
    </>
  );
}
