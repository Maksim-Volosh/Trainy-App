import { useCallback, useEffect, useState } from 'react';

import {
  ApiError,
  deleteProgram,
  getProgram,
  getProgramDefaults,
  saveProgram,
  type ExerciseSummary,
  type ProgramDefaults,
} from '../api/client';
import { LoadError, Sheet, Skeleton } from '../components';
import { t, type TranslationKey } from '../i18n';
import { confirm } from '../telegram';
import { useLoad } from '../useLoad';
import {
  emptyDraft,
  newKey,
  toDraft,
  isPairedWithNext,
  pairWithNext,
  toRequest,
  type DayDraft,
  type Draft,
  type ItemDraft,
  timedGoal,
  type TargetDraft,
} from './programDraft';
import { ExerciseFields, ExerciseMenu, TargetFields } from './ProgramFields';
import { formatItem } from './programFormat';
import { moved, useDragOrder, type RowProps } from './useDragOrder';
import { Icon } from '../icons';
import { Thumb } from '../animations/ExerciseVideo';

interface Props {
  id: number | null;
  onUnsaved: (value: boolean) => void;
  /** While a step of a new program is open, Telegram's back button leads one step back. */
  onStepBack: (handler: (() => boolean) | null) => void;
  onPick: (picked: (exercise: ExerciseSummary) => void) => void;
  onChanged: () => void;
  /** The program is stored: the screen is done. */
  onSaved: () => void;
  onDeleted: () => void;
}

const WEEKDAYS = [1, 2, 3, 4, 5, 6, 7] as const;

/** Fields keep their own touches: holding one must not start moving the row. */
const FIELD = 'input, select, textarea, button';

function Item(props: {
  item: ItemDraft;
  shared: TargetDraft;
  config: ProgramDefaults;
  onChange: (changes: Partial<ItemDraft>) => void;
  onRemove: () => void;
  /** Undefined for the last exercise of a day. */
  superset?: { on: boolean; set: (on: boolean) => void };
  row: RowProps;
}) {
  const { item, row } = props;
  const [menu, setMenu] = useState(false);
  return (
    <>
      <details
        {...row}
        className={['card', 'movable', row.className].filter(Boolean).join(' ')}
        onPointerDown={(event) => {
          if (!(event.target as Element).closest(FIELD)) row.onPointerDown(event);
        }}
      >
        <summary>
          <Thumb slug={item.slug ?? null} image={null} />
          <span className="plan-text">
            <span>{item.name}</span>
            <small>{formatItem(item, props.shared)}</small>
          </span>
          <span className="grip">
            <Icon name="grip" />
          </span>
        </summary>
        <ExerciseFields
          item={item}
          shared={props.shared}
          onChange={props.onChange}
          onMenu={() => setMenu(true)}
        />
      </details>
      {menu && (
        <ExerciseMenu
          item={item}
          shared={props.shared}
          config={props.config}
          onChange={props.onChange}
          superset={props.superset}
          onRemove={props.onRemove}
          onClose={() => setMenu(false)}
        />
      )}
    </>
  );
}

/** The exercises of one day: hold one and drag it to change the order. */
function Items(props: {
  day: DayDraft;
  shared: TargetDraft;
  config: ProgramDefaults;
  onChange: (update: (day: DayDraft) => DayDraft) => void;
}) {
  const { day, onChange } = props;
  const drag = useDragOrder((from, to) =>
    onChange((d) => ({ ...d, items: moved(d.items, from, to) })),
  );
  if (day.items.length === 0) return null;
  return (
    <div className="stack drag-list">
      {day.items.map((item, position) => (
        <Item
          key={item.key}
          item={item}
          shared={props.shared}
          config={props.config}
          row={drag(position)}
          superset={
            position < day.items.length - 1
              ? {
                  on: isPairedWithNext(day.items, position),
                  set: (on) =>
                    onChange((d) => ({ ...d, items: pairWithNext(d.items, position, on) })),
                }
              : undefined
          }
          onChange={(changes) =>
            onChange((d) => ({
              ...d,
              items: d.items.map((i) => (i.key === item.key ? { ...i, ...changes } : i)),
            }))
          }
          onRemove={() =>
            onChange((d) => ({ ...d, items: d.items.filter((i) => i.key !== item.key) }))
          }
        />
      ))}
    </div>
  );
}

function Form(props: Props & { initial: Draft; defaults: ProgramDefaults }) {
  const { defaults, onUnsaved } = props;
  const [draft, setDraft] = useState(props.initial);
  const [status, setStatus] = useState<'idle' | 'saving' | 'saved'>('idle');
  const [problem, setProblem] = useState<TranslationKey>();
  // A new program is asked about step by step: the name, then the sets, then the first day.
  const [step, setStep] = useState(props.initial.id === null ? 0 : 2);
  // The day whose menu (copy, remove) is open.
  const [menuDay, setMenuDay] = useState<number | null>(null);
  // The days shown without their exercises, to be put in another order.
  const [ordering, setOrdering] = useState(false);
  const { onStepBack } = props;
  useEffect(() => {
    onStepBack(
      step === 1
        ? () => {
            setStep(0);
            return true;
          }
        : null,
    );
    return () => onStepBack(null);
  }, [step, onStepBack]);

  const change = useCallback(
    (update: (current: Draft) => Draft) => {
      setDraft(update);
      setStatus('idle');
      setProblem(undefined);
      onUnsaved(true);
    },
    [onUnsaved],
  );
  const dragDay = useDragOrder((from, to) =>
    change((current) => ({ ...current, days: moved(current.days, from, to) })),
  );
  const changeDay = (key: number, update: (day: DayDraft) => DayDraft) =>
    change((current) => ({
      ...current,
      days: current.days.map((day) => (day.key === key ? update(day) : day)),
    }));

  const addDay = () =>
    change((current) => {
      // The first weekday no other day has yet.
      const taken = current.days.flatMap((day) => day.weekdays);
      const free = WEEKDAYS.find((weekday) => !taken.includes(weekday));
      return {
        ...current,
        days: [
          ...current.days,
          {
            key: newKey(),
            id: null,
            name: t('program.dayDefault', { number: `${current.days.length + 1}` }),
            weekdays: free ? [free] : [],
            items: [],
          },
        ],
      };
    });

  const copyDay = (index: number) =>
    change((current) => {
      const source = current.days[index];
      const items = source.items.map((item) => ({ ...item, key: newKey() }));
      const copy = { ...source, key: newKey(), id: null, items };
      const days = [...current.days.slice(0, index + 1), copy, ...current.days.slice(index + 1)];
      return { ...current, days };
    });

  const removeDay = async (day: DayDraft) => {
    setMenuDay(null);
    if (day.items.length > 0 && !(await confirm(t('program.dayRemoveConfirm')))) return;
    change((current) => ({ ...current, days: current.days.filter((d) => d.key !== day.key) }));
  };

  const addExercise = (dayKey: number) =>
    props.onPick((exercise) =>
      changeDay(dayKey, (day) => ({
        ...day,
        items: [
          ...day.items,
          {
            key: newKey(),
            ...draft.defaults,
            ...(isTimed(exercise.record_type)
              ? { ...timedGoal(exercise.record_type === 'cardio' ? 1200 : 30), custom: true }
              : {}),
            record_type: exercise.record_type,
            exercise_id: exercise.id,
            name: exercise.name,
            slug: exercise.slug ?? null,
            rest: '',
            custom: isTimed(exercise.record_type),
            priority: null,
            superset: null,
            warmup: null,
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
        props.onSaved();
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

  if (step === 0) {
    return (
      <div className="program-form">
        <h1>{t('program.askName')}</h1>
        <input
          data-coach="program-name"
          aria-label={t('program.name')}
          value={draft.name}
          maxLength={80}
          autoFocus
          onChange={(event) => change((c) => ({ ...c, name: event.target.value }))}
        />
        <button
          type="button"
          className="bottom push"
          disabled={draft.name.trim() === ''}
          onClick={() => setStep(1)}
        >
          {t('onboarding.next')}
        </button>
      </div>
    );
  }
  if (step === 1) {
    return (
      <div className="program-form">
        <h1>{t('program.askTarget')}</h1>
        <TargetFields
          noScheme
          value={draft.defaults}
          config={defaults}
          onChange={(changes) => change((c) => ({ ...c, defaults: { ...c.defaults, ...changes } }))}
        />
        <button
          type="button"
          className="bottom push"
          onClick={() => {
            // The first day is made at once, empty.
            if (draft.days.length === 0) addDay();
            setStep(2);
          }}
        >
          {t('onboarding.next')}
        </button>
      </div>
    );
  }
  if (draft.id === null && draft.days.length === 0) {
    return (
      <div className="program-form">
        <h1>{draft.name}</h1>
        <button data-coach="add-day" type="button" className="bottom push" onClick={addDay}>
          {t('program.addDay')}
        </button>
      </div>
    );
  }

  return (
    <div className="program-form">
      {draft.id === null ? (
        // A new program has just been asked its name and sets: they are not shown again.
        <h1>{draft.name}</h1>
      ) : (
        <>
          <h1>{t('program.editTitle')}</h1>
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
              onChange={(changes) =>
                change((c) => ({ ...c, defaults: { ...c.defaults, ...changes } }))
              }
            />
          </section>
        </>
      )}

      <div className="stack drag-list">
        {draft.days.map((day) => {
          return (
            <section key={day.key} className="day">
              <div className="day-head">
                <label>
                  {t('program.dayName')}
                  <input
                    value={day.name}
                    maxLength={80}
                    onChange={(event) =>
                      changeDay(day.key, (d) => ({ ...d, name: event.target.value }))
                    }
                  />
                </label>
                <button
                  type="button"
                  className="icon"
                  aria-label={t('program.dayMenu')}
                  aria-haspopup="dialog"
                  onClick={() => setMenuDay(day.key)}
                >
                  <Icon name="more" />
                </button>
              </div>
              <div className="row compact" role="group" aria-label={t('program.weekday')}>
                {WEEKDAYS.map((weekday) => (
                  <button
                    key={weekday}
                    type="button"
                    className="chip"
                    aria-pressed={day.weekdays.includes(weekday)}
                    onClick={() => changeDay(day.key, (d) => ({ ...d, weekdays: [weekday] }))}
                  >
                    {t(`weekday.${weekday}`)}
                  </button>
                ))}
              </div>
              <Items
                day={day}
                shared={draft.defaults}
                config={defaults}
                onChange={(update) => changeDay(day.key, update)}
              />
              <button
                data-coach="add-exercise"
                type="button"
                className="secondary"
                onClick={() => addExercise(day.key)}
              >
                {t('program.addExercise')}
              </button>
            </section>
          );
        })}
      </div>
      <button data-coach="add-day" type="button" className="secondary push" onClick={addDay}>
        {t('program.addDay')}
      </button>
      {ordering && (
        <Sheet title={t('program.reorderTitle')} onClose={() => setOrdering(false)}>
          <p className="hint">{t('program.reorderHint')}</p>
          <div className="stack drag-list">
            {draft.days.map((day, index) => {
              const row = dragDay(index);
              return (
                <div
                  key={day.key}
                  {...row}
                  className={['card', 'movable', 'day-order', row.className]
                    .filter(Boolean)
                    .join(' ')}
                >
                  <strong>{day.name || `${index + 1}`}</strong>
                  <span className="grip">
                    <Icon name="grip" />
                  </span>
                </div>
              );
            })}
          </div>
        </Sheet>
      )}
      {menuDay !== null &&
        (() => {
          const index = draft.days.findIndex((d) => d.key === menuDay);
          if (index < 0) return null;
          return (
            <Sheet title={t('program.dayMenu')} onClose={() => setMenuDay(null)}>
              <button
                type="button"
                className="choice"
                onClick={() => {
                  setMenuDay(null);
                  copyDay(index);
                }}
              >
                <strong>{t('program.copyDay')}</strong>
              </button>
              {draft.days.length > 1 && (
                <button
                  type="button"
                  className="choice"
                  onClick={() => {
                    setMenuDay(null);
                    setOrdering(true);
                  }}
                >
                  <strong>{t('program.reorderDays')}</strong>
                </button>
              )}
              <hr />
              <button
                type="button"
                className="choice danger"
                onClick={() => void removeDay(draft.days[index])}
              >
                <strong>{t('program.removeDay')}</strong>
              </button>
            </Sheet>
          );
        })()}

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
    </div>
  );
}

const isTimed = (kind?: string) => kind === 'cardio' || kind === 'time';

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
