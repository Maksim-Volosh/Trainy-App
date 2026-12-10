import { useCallback, useState } from 'react';

import {
  ApiError,
  deleteProgram,
  getProgram,
  getProgramDefaults,
  saveProgram,
  type ExerciseSummary,
  type ProgramDefaults,
  type Schedule,
} from '../api/client';
import { LoadError, Skeleton } from '../components';
import { t, type TranslationKey } from '../i18n';
import { confirm } from '../telegram';
import { useLoad } from '../useLoad';
import {
  emptyDraft,
  move,
  newKey,
  toDraft,
  toRequest,
  type DayDraft,
  type Draft,
  type ItemDraft,
  type TargetDraft,
} from './programDraft';
import { ExerciseSettings, TargetFields } from './ProgramFields';
import { formatItem } from './programFormat';

interface Props {
  id: number | null;
  onUnsaved: (value: boolean) => void;
  onPick: (picked: (exercise: ExerciseSummary) => void) => void;
  onChanged: () => void;
  onDeleted: () => void;
}

const WEEKDAYS = [1, 2, 3, 4, 5, 6, 7] as const;

function Controls(props: {
  onMove: (shift: number) => void;
  onCopy?: () => void;
  onRemove: () => void;
}) {
  return (
    <div className="row compact">
      <button type="button" className="secondary" onClick={() => props.onMove(-1)}>
        {t('program.up')}
      </button>
      <button type="button" className="secondary" onClick={() => props.onMove(1)}>
        {t('program.down')}
      </button>
      {props.onCopy && (
        <button type="button" className="secondary" onClick={props.onCopy}>
          {t('program.copy')}
        </button>
      )}
      <button type="button" className="secondary" onClick={props.onRemove}>
        {t('program.remove')}
      </button>
    </div>
  );
}

function Item(props: {
  item: ItemDraft;
  shared: TargetDraft;
  config: ProgramDefaults;
  onChange: (changes: Partial<ItemDraft>) => void;
  onMove: (shift: number) => void;
  onRemove: () => void;
}) {
  const { item } = props;
  return (
    <details className="card">
      <summary>
        {item.name} <small>{formatItem(item, props.shared)}</small>
      </summary>
      <ExerciseSettings
        item={item}
        shared={props.shared}
        config={props.config}
        onChange={props.onChange}
      />
      <Controls onMove={props.onMove} onRemove={props.onRemove} />
    </details>
  );
}

function Form(props: Props & { initial: Draft; defaults: ProgramDefaults }) {
  const { defaults, onUnsaved } = props;
  const [draft, setDraft] = useState(props.initial);
  const [status, setStatus] = useState<'idle' | 'saving' | 'saved'>('idle');
  const [problem, setProblem] = useState<TranslationKey>();

  const change = useCallback(
    (update: (current: Draft) => Draft) => {
      setDraft(update);
      setStatus('idle');
      setProblem(undefined);
      onUnsaved(true);
    },
    [onUnsaved],
  );
  const changeDay = (key: number, update: (day: DayDraft) => DayDraft) =>
    change((current) => ({
      ...current,
      days: current.days.map((day) => (day.key === key ? update(day) : day)),
    }));

  const addDay = () =>
    change((current) => ({
      ...current,
      days: [
        ...current.days,
        {
          key: newKey(),
          id: null,
          name: t('program.dayDefault', { number: `${current.days.length + 1}` }),
          weekdays: [],
          items: [],
        },
      ],
    }));

  const copyDay = (index: number) =>
    change((current) => {
      const source = current.days[index];
      const items = source.items.map((item) => ({ ...item, key: newKey() }));
      const copy = { ...source, key: newKey(), id: null, items };
      const days = [...current.days.slice(0, index + 1), copy, ...current.days.slice(index + 1)];
      return { ...current, days };
    });

  const addExercise = (dayKey: number) =>
    props.onPick((exercise) =>
      changeDay(dayKey, (day) => ({
        ...day,
        items: [
          ...day.items,
          {
            key: newKey(),
            ...draft.defaults,
            exercise_id: exercise.id,
            name: exercise.name,
            rest: '',
            custom: false,
          },
        ],
      })),
    );

  const save = () => {
    setStatus('saving');
    saveProgram(draft.id, toRequest(draft)).then(
      (saved) => {
        // The stored days now have IDs, so saving again updates instead of adding.
        setDraft(toDraft(saved));
        setStatus('saved');
        onUnsaved(false);
        props.onChanged();
      },
      (error: unknown) => {
        const invalid = error instanceof ApiError && error.status === 422;
        setProblem(invalid ? 'program.invalid' : 'notSaved');
        setStatus('idle');
      },
    );
  };

  const remove = async (id: number) => {
    if (!(await confirm(t('program.deleteConfirm')))) return;
    deleteProgram(id).then(props.onDeleted, () => setProblem('notSaved'));
  };

  return (
    <>
      <h1>{t(draft.id === null ? 'program.newTitle' : 'program.editTitle')}</h1>
      <label>
        {t('program.name')}
        <input
          data-coach="program-name"
          value={draft.name}
          maxLength={80}
          onChange={(event) => change((c) => ({ ...c, name: event.target.value }))}
        />
      </label>
      <section className="card">
        <h2>{t('program.shared')}</h2>
        <TargetFields
          value={draft.defaults}
          config={defaults}
          onChange={(changes) => change((c) => ({ ...c, defaults: { ...c.defaults, ...changes } }))}
        />
      </section>
      <label>
        {t('program.schedule')}
        <select
          value={draft.schedule}
          onChange={(event) => change((c) => ({ ...c, schedule: event.target.value as Schedule }))}
        >
          <option value="rotation">{t('schedule.rotation')}</option>
          <option value="weekdays">{t('schedule.weekdays')}</option>
        </select>
      </label>

      {draft.days.map((day, index) => (
        <section className="day" key={day.key}>
          <label>
            {t('program.dayName')}
            <input
              value={day.name}
              maxLength={80}
              onChange={(event) => changeDay(day.key, (d) => ({ ...d, name: event.target.value }))}
            />
          </label>
          {draft.schedule === 'weekdays' && (
            <div className="row compact">
              {WEEKDAYS.map((weekday) => (
                <button
                  key={weekday}
                  type="button"
                  className="chip"
                  aria-pressed={day.weekdays.includes(weekday)}
                  onClick={() =>
                    changeDay(day.key, (d) => ({
                      ...d,
                      weekdays: d.weekdays.includes(weekday)
                        ? d.weekdays.filter((value) => value !== weekday)
                        : [...d.weekdays, weekday],
                    }))
                  }
                >
                  {t(`weekday.${weekday}`)}
                </button>
              ))}
            </div>
          )}
          {day.items.map((item, position) => (
            <Item
              key={item.key}
              item={item}
              shared={draft.defaults}
              config={defaults}
              onChange={(changes) =>
                changeDay(day.key, (d) => ({
                  ...d,
                  items: d.items.map((i) => (i.key === item.key ? { ...i, ...changes } : i)),
                }))
              }
              onMove={(shift) =>
                changeDay(day.key, (d) => ({ ...d, items: move(d.items, position, shift) }))
              }
              onRemove={() =>
                changeDay(day.key, (d) => ({
                  ...d,
                  items: d.items.filter((i) => i.key !== item.key),
                }))
              }
            />
          ))}
          <button
            data-coach="add-exercise"
            type="button"
            className="secondary"
            onClick={() => addExercise(day.key)}
          >
            {t('program.addExercise')}
          </button>
          <Controls
            onMove={(shift) => change((c) => ({ ...c, days: move(c.days, index, shift) }))}
            onCopy={() => copyDay(index)}
            onRemove={() =>
              change((c) => ({ ...c, days: c.days.filter((d) => d.key !== day.key) }))
            }
          />
        </section>
      ))}
      <button data-coach="add-day" type="button" className="secondary" onClick={addDay}>
        {t('program.addDay')}
      </button>

      {draft.id !== null && (
        <button type="button" className="secondary" onClick={() => void remove(draft.id!)}>
          {t('program.delete')}
        </button>
      )}
      {problem && <p className="error">{t(problem)}</p>}
      <button
        data-coach="save-program"
        type="button"
        className="bottom"
        onClick={save}
        disabled={status === 'saving'}
      >
        {status === 'saved' ? t('saved') : t('save')}
      </button>
    </>
  );
}

export function ProgramEditor(props: Props) {
  // The ID the screen was opened with: saving a new program must not reload it.
  const [id] = useState(props.id);
  const load = useCallback(
    () =>
      Promise.all([
        id === null ? getProgramDefaults().then(emptyDraft) : getProgram(id).then(toDraft),
        getProgramDefaults(),
      ]),
    [id],
  );
  const { data, error, reload } = useLoad(load);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  return <Form {...props} initial={data[0]} defaults={data[1]} />;
}
