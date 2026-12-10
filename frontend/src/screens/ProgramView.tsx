/** A program to read; a tap on an exercise sets up that exercise alone. */
import { useCallback, useState } from 'react';

import {
  activateProgram,
  getProgram,
  getProgramDefaults,
  saveProgram,
  type ProgramDefaults,
} from '../api/client';
import { LoadError, Skeleton } from '../components';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { toDraft, toRequest, type Draft, type ItemDraft } from './programDraft';
import { ExerciseSettings } from './ProgramFields';
import { formatItem, formatTarget } from './programFormat';

interface Props {
  id: number;
  version: number;
  onEdit: () => void;
  onChanged: () => void;
}

function View(props: Props & { initial: Draft; config: ProgramDefaults }) {
  const [draft, setDraft] = useState(props.initial);
  // The one exercise being set up, with its unsaved changes.
  const [open, setOpen] = useState<ItemDraft>();
  const [failed, setFailed] = useState(false);

  const save = (item: ItemDraft) => {
    const changed = {
      ...draft,
      days: draft.days.map((day) => ({
        ...day,
        items: day.items.map((other) => (other.key === item.key ? item : other)),
      })),
    };
    setFailed(false);
    saveProgram(draft.id, toRequest(changed)).then(
      (saved) => {
        setDraft(toDraft(saved));
        setOpen(undefined);
        props.onChanged();
      },
      () => setFailed(true),
    );
  };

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
      {!draft.is_active && (
        <button type="button" className="secondary" onClick={() => void activate()}>
          {t('program.activate')}
        </button>
      )}
      {draft.days.some((day) => day.items.length) && (
        <p className="hint">{t('program.viewHint')}</p>
      )}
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
                  className="card plan-row"
                  aria-expanded={open?.key === item.key}
                  onClick={() => setOpen(open?.key === item.key ? undefined : item)}
                >
                  <span>{item.name}</span>
                  <small>{formatItem(item, draft.defaults)}</small>
                </button>
                {open?.key === item.key && (
                  <div className="suggestion">
                    <ExerciseSettings
                      item={open}
                      shared={draft.defaults}
                      config={props.config}
                      onChange={(changes) => setOpen({ ...open, ...changes })}
                    />
                    <button type="button" onClick={() => save(open)}>
                      {t('save')}
                    </button>
                  </div>
                )}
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
    return Promise.all([getProgram(id).then(toDraft), getProgramDefaults()]);
  }, [id, version]);
  const { data, error, reload } = useLoad(load);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  // The key drops local state when the editor has changed the program.
  return <View key={version} {...props} initial={data[0]} config={data[1]} />;
}
