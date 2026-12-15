/** What a program lacks and the exercises that could be added: three to choose from, one advised. */
import { useCallback, useState } from 'react';

import {
  applyImprovement,
  getImprovement,
  previewImprovement,
  type ExerciseSummary,
  type ImproveRequest,
  type ImprovePreview,
  type Program,
} from '../api/client';
import { LoadError, Skeleton } from '../components';
import { formatNumber } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';

interface Pick {
  exercise_id: number;
  name: string;
  day_id: number;
  sets: number;
}

type Time = 'trim' | 'extend';

const round = (value: number) => formatNumber(Math.round(value * 10) / 10);

export function ImproveGaps({
  id,
  version,
  onPick,
  onCreated,
}: {
  id: number;
  version: number;
  onPick: (picked: (exercise: ExerciseSummary) => void) => void;
  onCreated: (program: Program) => void;
}) {
  const load = useCallback(() => {
    void version;
    return getImprovement(id);
  }, [id, version]);
  const { data, error, reload } = useLoad(load);
  // What the person changed; until then the advised exercise is chosen for every gap.
  const [edited, setEdited] = useState<Record<string, Pick> | null>(null);
  const [asking, setAsking] = useState<{
    now: ImprovePreview;
    trimmed: ImprovePreview;
    request: ImproveRequest;
  } | null>(null);
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  if (data.gaps.length === 0) return null;
  // No entry for a muscle means it is left as it is.
  const chosen: Record<string, Pick> =
    edited ??
    Object.fromEntries(
      data.gaps.map((gap) => [
        gap.muscle,
        {
          exercise_id: gap.options[0].exercise_id,
          name: gap.options[0].name,
          day_id: gap.day_id,
          sets: gap.sets_per_visit,
        },
      ]),
    );
  const setChosen = (next: Record<string, Pick>) => setEdited(next);

  const request = (time?: Time): ImproveRequest => ({
    choices: Object.entries(chosen).map(([muscle, pick]) => ({
      muscle: muscle as ImproveRequest['choices'][number]['muscle'],
      exercise_id: pick.exercise_id,
      day_id: pick.day_id,
      sets: pick.sets,
    })),
    time,
  });

  const create = async () => {
    setBusy(true);
    setFailed(false);
    try {
      const body = request();
      const now = await previewImprovement(id, body);
      if (!now.days.some((day) => day.over)) {
        onCreated(await applyImprovement(id, body));
        return;
      }
      const trimmed = await previewImprovement(id, request('trim'));
      setAsking({ now, trimmed, request: body });
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  };

  const apply = async (time: Time) => {
    setBusy(true);
    setFailed(false);
    try {
      onCreated(await applyImprovement(id, request(time)));
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  };

  const picked = Object.keys(chosen).length;
  const longest = asking ? Math.max(...asking.now.days.map((day) => day.after)) : 0;
  const raised = Math.ceil(longest / 5) * 5;
  const removed = asking?.trimmed.days.flatMap((day) => day.removed) ?? [];
  const fits = asking ? asking.trimmed.days.every((day) => !day.over) : false;

  return (
    <>
      <h2 className="label">{t('improve.add.title')}</h2>
      <p className="hint">{t('improve.add.sub')}</p>
      {data.gaps.map((gap) => {
        const pick = chosen[gap.muscle] as Pick | undefined;
        const own =
          pick !== undefined && !gap.options.some((o) => o.exercise_id === pick.exercise_id);
        return (
          <section key={gap.muscle} className="card improve-gap">
            <strong>
              {t('improve.add.gap', {
                muscle: t(`muscle.${gap.muscle}`),
                sets: round(gap.sets),
                target: `${gap.target}`,
              })}
            </strong>
            <div className="improve-options" role="group" aria-label={t(`muscle.${gap.muscle}`)}>
              {gap.options.map((option, index) => (
                <button
                  key={option.exercise_id}
                  type="button"
                  className="secondary"
                  aria-pressed={pick?.exercise_id === option.exercise_id}
                  onClick={() =>
                    setChosen({
                      ...chosen,
                      [gap.muscle]: {
                        exercise_id: option.exercise_id,
                        name: option.name,
                        day_id: pick?.day_id ?? gap.day_id,
                        sets: pick?.sets ?? gap.sets_per_visit,
                      },
                    })
                  }
                >
                  <span>{option.name}</span>
                  {index === 0 && <small>{t('improve.add.recommended')}</small>}
                </button>
              ))}
              <button
                type="button"
                className="secondary"
                aria-pressed={own}
                onClick={() =>
                  onPick((exercise) =>
                    setEdited((current) => {
                      const base = current ?? chosen;
                      return {
                        ...base,
                        [gap.muscle]: {
                          exercise_id: exercise.id,
                          name: exercise.name,
                          day_id: base[gap.muscle]?.day_id ?? gap.day_id,
                          sets: base[gap.muscle]?.sets ?? gap.sets_per_visit,
                        },
                      };
                    }),
                  )
                }
              >
                <span>
                  {own ? t('improve.add.ownPicked', { name: pick.name }) : t('improve.add.own')}
                </span>
              </button>
              <button
                type="button"
                className="secondary"
                aria-pressed={pick === undefined}
                onClick={() => {
                  const rest = { ...chosen };
                  delete rest[gap.muscle];
                  setChosen(rest);
                }}
              >
                <span>{t('improve.add.skip')}</span>
              </button>
            </div>
            {pick && (
              <label className="improve-day">
                {t('improve.add.day')}
                <select
                  value={pick.day_id}
                  onChange={(event) =>
                    setChosen({
                      ...chosen,
                      [gap.muscle]: { ...pick, day_id: Number(event.target.value) },
                    })
                  }
                >
                  {data.days.map((day) => (
                    <option key={day.id} value={day.id}>
                      {day.name}
                    </option>
                  ))}
                </select>
                <span>{t('improve.add.sets', { count: `${pick.sets}` })}</span>
              </label>
            )}
          </section>
        );
      })}
      <p className="hint">{t('improve.add.note')}</p>
      {asking === null ? (
        <button type="button" disabled={picked === 0 || busy} onClick={() => void create()}>
          {t(busy ? 'improve.add.creating' : 'improve.add.create')}
        </button>
      ) : (
        <section className="card" aria-live="polite">
          <h2>{t('improve.time.title')}</h2>
          {asking.now.days
            .filter((day) => day.over)
            .map((day) => (
              <p key={day.name} className="hint">
                {t('improve.time.row', {
                  day: day.name,
                  after: `${day.after}`,
                  before: `${day.before}`,
                  budget: `${data.budget_minutes ?? ''}`,
                })}
              </p>
            ))}
          {fits ? (
            <button type="button" disabled={busy} onClick={() => void apply('trim')}>
              {t('improve.time.trim')}
            </button>
          ) : (
            <p className="hint">{t('improve.time.trimShort')}</p>
          )}
          {fits && removed.length > 0 && (
            <small className="hint">
              {t('improve.time.trimSub', { names: removed.join(', ') })}
            </small>
          )}
          <button
            type="button"
            className="secondary"
            disabled={busy}
            onClick={() => void apply('extend')}
          >
            {t('improve.time.extend')}
          </button>
          <small className="hint">{t('improve.time.extendSub', { minutes: `${raised}` })}</small>
        </section>
      )}
      {failed && <p className="error">{t('improve.failed')}</p>}
    </>
  );
}
