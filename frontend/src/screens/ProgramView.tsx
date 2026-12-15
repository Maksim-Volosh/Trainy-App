/** A program to read; a tap on an exercise opens its card. The settings live in the editor. */
import { useCallback, useState } from 'react';

import { activateProgram, getProgram, type Adjustment } from '../api/client';
import { LoadError, Skeleton } from '../components';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { Thumb } from '../animations/ExerciseVideo';
import { Adjustments } from './Adjustments';
import { toDraft, type Draft } from './programDraft';
import { formatItem, formatTarget } from './programFormat';

interface Props {
  id: number;
  version: number;
  onEdit: () => void;
  /** The analysis of the program is switched off for now: no handler, no button. */
  onImprove?: () => void;
  onOpenExercise: (id: number) => void;
  onChanged: () => void;
}

function View(props: Props & { initial: Draft; adjustments: Adjustment[] }) {
  const [draft, setDraft] = useState(props.initial);
  const [failed, setFailed] = useState(false);

  const activate = () =>
    activateProgram(props.id).then(
      () => {
        setDraft((current) => ({ ...current, is_active: true }));
        props.onChanged();
      },
      () => setFailed(true),
    );

  return (
    <>
      <h1>{draft.name}</h1>
      <p className="hint">
        {t('program.sharedSummary', { target: formatTarget(draft.defaults) })} ·{' '}
        {t(`progression.${draft.defaults.progression}`)}
      </p>
      <button type="button" className="secondary" onClick={props.onEdit}>
        {t('program.edit')}
      </button>
      {props.onImprove && (
        <button type="button" className="secondary" onClick={props.onImprove}>
          {t('improve.open')}
        </button>
      )}
      {!draft.is_active && (
        <button type="button" className="secondary" onClick={() => void activate()}>
          {t('program.activate')}
        </button>
      )}
      <Adjustments adjustments={props.adjustments} />
      {draft.days.map((day) => (
        <section className="day" key={day.key}>
          <h2>
            {day.name}
            {draft.schedule === 'weekdays' && day.weekdays.length > 0 && (
              <small> · {day.weekdays.map((d) => t(`weekday.${d as 1}`)).join(', ')}</small>
            )}
          </h2>
          <ul className="list stack">
            {day.items.map((item) => (
              <li key={item.key}>
                <button
                  type="button"
                  data-coach="plan-row"
                  className="card plan-row with-thumb"
                  onClick={() => props.onOpenExercise(item.exercise_id)}
                >
                  <Thumb slug={item.slug ?? null} image={null} />
                  <span className="plan-text">
                    <span>{item.name}</span>
                    <small>{formatItem(item, draft.defaults)}</small>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      ))}
      {failed && <p className="error">{t('notSaved')}</p>}
    </>
  );
}

export function ProgramView(props: Props) {
  const { id, version } = props;
  const load = useCallback(() => {
    void version;
    return getProgram(id).then((program) => ({
      draft: toDraft(program),
      adjustments: program.adjustments,
    }));
  }, [id, version]);
  const { data, error, reload } = useLoad(load);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  // The key drops local state when the editor has changed the program.
  return <View key={version} {...props} initial={data.draft} adjustments={data.adjustments} />;
}
