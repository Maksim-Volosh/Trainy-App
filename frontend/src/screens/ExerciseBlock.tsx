import { useState } from 'react';

import {
  getReplacements,
  type LoggedSet,
  type Replacement,
  type ReplaceReason,
  type SetValues,
  type WorkoutExercise,
} from '../api/client';
import { Chips, Cup } from '../components';
import { formatDate, formatSet, formatWeight, parseNumber } from '../format';
import { options, t } from '../i18n';
import { confirm } from '../telegram';
import { SetRow, toFieldText, typeMark, type Fields } from './SetRow';
import { SuggestionBlock } from './SuggestionBlock';

const RESERVES = [0, 1, 2, 3, 4];

function toValues(fields: Fields): Pick<SetValues, 'type' | 'weight' | 'reps'> | null {
  const weight = parseNumber(fields.weight);
  const reps = parseNumber(fields.reps);
  if (weight === null || reps === null || reps < 0 || !Number.isInteger(reps)) return null;
  return { type: fields.type, weight, reps };
}

export interface ExerciseActions {
  log: (values: SetValues, nextIsDrop: boolean, key: string) => Promise<boolean>;
  update: (setId: number, values: SetValues) => void;
  remove: (setId: number) => void;
  removeExercise: () => void;
  move: (direction: -1 | 1) => void;
  replace: (exerciseId: number, reason: ReplaceReason) => void;
  pickReplacement: (reason: ReplaceReason) => void;
  open: () => void;
}

interface Props {
  workoutId: number;
  item: WorkoutExercise;
  active: boolean;
  first: boolean;
  last: boolean;
  actions: ExerciseActions;
}

function DoneSet(props: {
  set: LoggedSet;
  number: number;
  step: number;
  minWeight: number;
  askReserve: boolean;
  actions: ExerciseActions;
}) {
  const { set, number, actions } = props;
  const [fields, setFields] = useState<Fields>();
  const [note, setNote] = useState('');
  const values: SetValues = {
    type: set.type,
    weight: set.weight,
    reps: set.reps,
    reps_in_reserve: set.reps_in_reserve,
    note: set.note,
  };

  if (fields) {
    const edited = toValues(fields);
    return (
      <li className="set-edit">
        <div className="set-grid">
          <SetRow
            number={number}
            fields={fields}
            step={props.step}
            minWeight={props.minWeight}
            onChange={(change) => setFields({ ...fields, ...change })}
          />
        </div>
        <input
          aria-label={t('workout.setNote')}
          placeholder={t('workout.setNote')}
          value={note}
          maxLength={500}
          onChange={(event) => setNote(event.target.value)}
        />
        <div className="row compact">
          <button
            type="button"
            disabled={!edited}
            onClick={() => {
              actions.update(set.id, { ...values, ...edited, note: note.trim() || null });
              setFields(undefined);
            }}
          >
            {t('save')}
          </button>
          <button type="button" className="secondary" onClick={() => setFields(undefined)}>
            {t('workout.cancel')}
          </button>
          <button type="button" className="secondary" onClick={() => actions.remove(set.id)}>
            {t('workout.deleteSet')}
          </button>
        </div>
      </li>
    );
  }

  return (
    <li>
      <button
        type="button"
        className="set-done"
        onClick={() => {
          setNote(set.note ?? '');
          setFields({
            type: set.type,
            weight: toFieldText(set.weight),
            reps: `${set.reps}`,
          });
        }}
      >
        <span className="set-type">{typeMark(set.type, number)}</span>
        <span>
          {formatWeight(set.weight)} × {set.reps}
          {set.reps_in_reserve !== null && (
            <small>
              {t('workout.reserve')} {set.reps_in_reserve === 4 ? '4+' : set.reps_in_reserve}
            </small>
          )}
          {set.note && <small>{set.note}</small>}
        </span>
        {set.record && <Cup color={set.record.color} />}
      </button>
      {set.record?.form_returned && <p className="form-back">{t('workout.formBack')}</p>}
      {props.askReserve && set.type === 'work' && (
        <div className="reserve">
          <small>{t('workout.reserve')}</small>
          <Chips
            name={t('workout.reserve')}
            values={RESERVES}
            selected={set.reps_in_reserve}
            label={(value) => (value === 4 ? '4+' : `${value}`)}
            onSelect={(value) =>
              actions.update(set.id, {
                ...values,
                reps_in_reserve: value === set.reps_in_reserve ? null : value,
              })
            }
          />
        </div>
      )}
    </li>
  );
}

function ReplacePanel(props: {
  workoutId: number;
  itemId: number;
  actions: ExerciseActions;
  onClose: () => void;
}) {
  const [reason, setReason] = useState<ReplaceReason | null>(null);
  const [similar, setSimilar] = useState<Replacement[]>();

  const choose = (value: ReplaceReason) => {
    setReason(value);
    getReplacements(props.workoutId, props.itemId).then(setSimilar, () => setSimilar([]));
  };

  return (
    <div className="panel">
      <p>{t('replace.title')}</p>
      <Chips
        name={t('replace.title')}
        values={options<ReplaceReason>('replaceReason')}
        selected={reason}
        label={(value) => t(`replaceReason.${value}`)}
        onSelect={choose}
      />
      {reason === 'discomfort' && <p className="error">{t('replace.pain')}</p>}
      {reason && similar && (
        <>
          {similar.length === 0 && <p className="hint">{t('replace.none')}</p>}
          {similar.map((exercise) => (
            <button
              key={exercise.id}
              type="button"
              className="item"
              onClick={() => {
                props.actions.replace(exercise.id, reason);
                props.onClose();
              }}
            >
              {exercise.image ? (
                <img src={exercise.image} alt="" loading="lazy" />
              ) : (
                <span className="thumb" />
              )}
              <span>
                {exercise.name}
                {exercise.is_done && <small>{t('replace.done')}</small>}
              </span>
            </button>
          ))}
          <button
            type="button"
            className="secondary"
            onClick={() => {
              props.actions.pickReplacement(reason);
              props.onClose();
            }}
          >
            {t('replace.library')}
          </button>
        </>
      )}
      <button type="button" className="secondary" onClick={props.onClose}>
        {t('workout.cancel')}
      </button>
    </div>
  );
}

export function ExerciseBlock({ workoutId, item, active, first, last, actions }: Props) {
  const [panel, setPanel] = useState<'menu' | 'replace' | null>(null);
  const [extra, setExtra] = useState(0);
  // What the user typed, by the number of the row; the rest follows the server.
  const [edits, setEdits] = useState<Record<number, Partial<Fields>>>({});
  const [keys, setKeys] = useState<Record<number, string>>({});
  const [sending, setSending] = useState<number>();
  const [failed, setFailed] = useState(false);

  const done = item.sets;
  const minWeight = item.weight_type === 'assisted' ? -1000 : 0;
  const lastDone = done.at(-1);
  const fallback = {
    weight:
      lastDone?.weight ?? item.suggestion?.weight ?? (item.weight_type === 'added' ? 0 : null),
    reps: lastDone?.reps ?? item.plan?.reps_low ?? 8,
  };
  const planned = active ? item.planned : [];
  const count = active ? planned.length + extra + (planned.length + done.length ? 0 : 1) : 0;
  const rows = Array.from({ length: count }, (_, index) => {
    const number = done.length + index + 1;
    const base = planned[index] ?? planned.at(-1) ?? fallback;
    const fields: Fields = {
      type: 'work',
      weight: toFieldText(base.weight ?? fallback.weight),
      reps: `${base.reps}`,
      ...edits[number],
    };
    return { number, fields };
  });

  const edit = (number: number, change: Partial<Fields>) => {
    setEdits((current) => ({ ...current, [number]: { ...current[number], ...change } }));
  };
  // An easy set offers more weight; one tap puts it into all the rows still to do.
  const offer = item.adjustment?.code === 'offer_more' ? item.adjustment.weight : null;
  const takeOffer = (weight: number) =>
    rows.forEach((row) => edit(row.number, { weight: toFieldText(weight) }));

  const log = async (number: number, fields: Fields) => {
    const values = toValues(fields);
    if (!values) return;
    // The same key for a repeated tap, so the set is not stored twice.
    const key = keys[number] ?? crypto.randomUUID();
    setKeys((current) => ({ ...current, [number]: key }));
    setSending(number);
    setFailed(false);
    const nextIsDrop = edits[number + 1]?.type === 'drop';
    const stored = await actions.log(values, nextIsDrop, key);
    setSending(undefined);
    if (!stored) return setFailed(true);
    const without = <T,>(current: Record<number, T>) => {
      const rest = { ...current };
      delete rest[number];
      return rest;
    };
    setEdits(without);
    setKeys(without);
    if (index(number) >= planned.length) setExtra((value) => Math.max(0, value - 1));
  };
  const index = (number: number) => number - done.length - 1;

  const removeExercise = async () => {
    if (done.length && !(await confirm(t('workout.removeConfirm')))) return;
    actions.removeExercise();
  };

  const previous = item.previous;
  return (
    <section className="exercise" aria-label={item.name}>
      <header>
        <div>
          <h2>{item.name}</h2>
          {item.replaced_name && (
            <small>{t('workout.replaced', { name: item.replaced_name })}</small>
          )}
        </div>
        {active && (
          <button
            type="button"
            className="icon"
            data-coach="exercise-menu"
            aria-label={t('workout.menu')}
            aria-expanded={panel === 'menu'}
            onClick={() => setPanel(panel === 'menu' ? null : 'menu')}
          >
            ⋯
          </button>
        )}
      </header>

      {panel === 'menu' && (
        <div className="menu">
          <button type="button" className="chip" onClick={() => setPanel('replace')}>
            {t('workout.replace')}
          </button>
          <button
            type="button"
            className="chip"
            onClick={() => {
              setExtra(extra + 1);
              setPanel(null);
            }}
          >
            {t('workout.addSet')}
          </button>
          <button type="button" className="chip" onClick={actions.open}>
            {t('workout.about')}
          </button>
          <button type="button" className="chip" disabled={first} onClick={() => actions.move(-1)}>
            {t('workout.moveUp')}
          </button>
          <button type="button" className="chip" disabled={last} onClick={() => actions.move(1)}>
            {t('workout.moveDown')}
          </button>
          <button type="button" className="chip" onClick={() => void removeExercise()}>
            {t('workout.removeExercise')}
          </button>
        </div>
      )}
      {panel === 'replace' && (
        <ReplacePanel
          workoutId={workoutId}
          itemId={item.id}
          actions={actions}
          onClose={() => setPanel(null)}
        />
      )}

      {item.note && <p className="pinned">{item.note}</p>}
      {active && previous && (
        <p className="hint">
          {t('workout.previous', {
            sets: previous.sets.map(formatSet).join(', '),
            date: formatDate(previous.performed_on),
          })}
        </p>
      )}
      {active && item.suggestion && (
        <SuggestionBlock suggestion={item.suggestion} previous={previous} compact />
      )}
      {active && item.adjustment && (
        <p className="adjust">
          {t(`reason.${item.adjustment.code}`, {
            low: `${item.plan?.reps_low}`,
            high: `${item.plan?.reps_high}`,
            step: `${item.step}`,
          })}
          {item.adjustment.weight !== null && ` → ${formatWeight(item.adjustment.weight)}`}
        </p>
      )}
      {offer !== null && rows.some((row) => row.fields.weight !== toFieldText(offer)) && (
        <button type="button" onClick={() => takeOffer(offer)}>
          {t('workout.take', { weight: formatWeight(offer) })}
        </button>
      )}

      <ul className="list sets">
        {done.map((set, position) => (
          <DoneSet
            key={set.id}
            set={set}
            number={position + 1}
            step={item.step}
            minWeight={minWeight}
            askReserve={active && position === done.length - 1}
            actions={actions}
          />
        ))}
        {rows.map(({ number, fields }) => (
          <li key={`new-${number}`} className="set-grid">
            <SetRow
              number={number}
              fields={fields}
              step={item.step}
              minWeight={minWeight}
              onChange={(change) => edit(number, change)}
            />
            <button
              type="button"
              className="check-set"
              data-coach="check"
              aria-label={t('workout.done', { number: `${number}` })}
              disabled={sending !== undefined || !toValues(fields)}
              onClick={() => void log(number, fields)}
            >
              ✓
            </button>
          </li>
        ))}
      </ul>
      {failed && <p className="error">{t('workout.notSent')}</p>}
      {active && rows.length === 0 && (
        <button type="button" className="secondary" onClick={() => setExtra(extra + 1)}>
          {t('workout.addSet')}
        </button>
      )}
    </section>
  );
}
