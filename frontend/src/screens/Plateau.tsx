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
import { LoadError, Sheet, Skeleton } from '../components';
import { formatDate, today } from '../format';
import { t } from '../i18n';
import { confirm } from '../telegram';
import { useLoad } from '../useLoad';

type Planned = Program['days'][number]['exercises'][number];

const SIMILAR = 6;
const MOST_SETS = 10;

interface Props {
  exerciseId: number;
  onClose: () => void;
  onChanged?: () => void;
  /** Replacing for one workout only; absent where there is no workout to start. */
  onToday?: () => void;
}

/** What to try when an exercise has not moved; changes go into the active program. */
export function PlateauSheet({ exerciseId, onClose, onChanged, onToday }: Props) {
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

  const title = t('plateau.title');
  if (error !== undefined || !data) {
    return (
      <Sheet title={title} onClose={onClose}>
        {error !== undefined ? <LoadError onRetry={reload} /> : <Skeleton />}
      </Sheet>
    );
  }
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

  const usual = exercise.is_compound ? [6, 10] : [12, 15];
  const [low, high] =
    planned?.reps_low === usual[0] && planned.reps_high === usual[1] ? [8, 12] : usual;
  const history = exercise.status_history;

  return (
    <Sheet title={title} onClose={onClose}>
      {failed && <p className="error">{t('notSaved')}</p>}
      {view === 'options' && (
        <>
          {history.length > 0 && (
            <p>
              {t('plateau.stuck', {
                count: `${history.length}`,
                date: formatDate(history[0].performed_on),
              })}
            </p>
          )}
          {planned ? (
            <>
              <button
                type="button"
                className="choice"
                onClick={() =>
                  void change(() => ({ reps_low: low, reps_high: high, custom: true }))
                }
              >
                <strong>{t('plateau.range', { range: `${low}–${high}` })}</strong>
                <small>{t('plateau.rangeHint')}</small>
              </button>
              {planned.sets < MOST_SETS && (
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
              )}
            </>
          ) : (
            <p className="hint">{t('plateau.noProgram')}</p>
          )}
          {(planned || onToday) && (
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
          <button type="button" className="choice" onClick={onClose}>
            <strong>{t('plateau.keep')}</strong>
          </button>
        </>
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
    </Sheet>
  );
}
