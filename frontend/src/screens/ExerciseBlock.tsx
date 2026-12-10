import { useState } from 'react';

import {
  getExercise,
  getReplacements,
  saveExerciseSettings,
  type LoggedSet,
  type Replacement,
  type ReplaceReason,
  type Suggestion,
  type SetValues,
  type WorkoutExercise,
} from '../api/client';
import { Chips, Cup, Sheet } from '../components';
import { formatDate, formatNumber, formatSet, formatWeight, parseNumber, today } from '../format';
import { options, t } from '../i18n';
import { confirm } from '../telegram';
import { SetEntry, toFieldText, typeMark, type Fields } from './SetRow';
import { SuggestionBlock } from './SuggestionBlock';
import { moved, useDragOrder } from './useDragOrder';
import { useSetQueue, type Edit } from './useSetQueue';

const RESERVES = [0, 1, 2, 3, 4];
const STEPS = [0.5, 1, 1.25, 2, 2.5, 5, 10];

const reserveLabel = (value: number) => (value === 4 ? '4+' : `${value}`);

function toValues(fields: Fields): Pick<SetValues, 'type' | 'weight' | 'reps'> | null {
  const weight = parseNumber(fields.weight);
  const reps = parseNumber(fields.reps);
  if (weight === null || reps === null || reps < 0 || !Number.isInteger(reps)) return null;
  return { type: fields.type, weight, reps };
}

export interface ExerciseActions {
  log: (values: SetValues, nextIsDrop: boolean, key: string) => Promise<boolean>;
  update: (setId: number, values: SetValues) => void;
  remove: (setId: number) => Promise<boolean>;
  removeExercise: () => void;
  replace: (exerciseId: number, reason: ReplaceReason) => void;
  pickReplacement: (reason: ReplaceReason) => void;
  skipRest: () => void;
  reload: () => void;
  open: () => void;
}

interface Props {
  workoutId: number;
  item: WorkoutExercise;
  active: boolean;
  /** Ask how many repetitions were left; the user may switch this off. */
  askReserve: boolean;
  actions: ExerciseActions;
  /** Set when there is somewhere to go after the last set. */
  onNext?: () => void;
}

/** A set that was pressed but not yet confirmed by the server. */
interface Pending {
  key: string;
  values: SetValues;
  failed: boolean;
}

function Reserve(props: { value: number | null; onChange: (value: number | null) => void }) {
  return (
    <div className="reserve" data-coach="reserve">
      <small>{t('workout.reserveAsk')}</small>
      <Chips
        name={t('workout.reserve')}
        values={RESERVES}
        selected={props.value}
        label={reserveLabel}
        onSelect={(value) => props.onChange(value === props.value ? null : value)}
      />
    </div>
  );
}

function SetText({ values }: { values: SetValues }) {
  return (
    <>
      {formatWeight(values.weight)} × {values.reps}
      {values.reps_in_reserve != null && (
        <small>
          {t('workout.reserve')} {reserveLabel(values.reps_in_reserve)}
        </small>
      )}
      {values.note && <small>{values.note}</small>}
    </>
  );
}

function DoneSet(props: {
  set: LoggedSet;
  number: number;
  item: WorkoutExercise;
  actions: ExerciseActions;
  /** Only inside a running workout. */
  onUncheck?: () => void;
}) {
  const { set, number, actions } = props;
  const [fields, setFields] = useState<Fields>();
  const [reserve, setReserve] = useState<number | null>(null);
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
        <SetEntry
          number={number}
          fields={fields}
          item={props.item}
          onChange={(change) => setFields({ ...fields, ...change })}
        />
        <Reserve value={reserve} onChange={setReserve} />
        <input
          aria-label={t('workout.setNote')}
          placeholder={t('workout.setNote')}
          value={note}
          maxLength={500}
          onChange={(event) => setNote(event.target.value)}
        />
        <button
          type="button"
          disabled={!edited}
          onClick={() => {
            actions.update(set.id, {
              ...values,
              ...edited,
              reps_in_reserve: reserve,
              note: note.trim() || null,
            });
            setFields(undefined);
          }}
        >
          {t('save')}
        </button>
        <div className="tools">
          <button type="button" className="secondary" onClick={() => setFields(undefined)}>
            {t('workout.cancel')}
          </button>
          <button
            type="button"
            className="secondary danger"
            onClick={() => void actions.remove(set.id)}
          >
            {t('workout.deleteSet')}
          </button>
        </div>
      </li>
    );
  }

  return (
    <li className={props.onUncheck && 'checkable'}>
      <button
        type="button"
        className="set-done"
        onClick={() => {
          setNote(set.note ?? '');
          setReserve(set.reps_in_reserve);
          setFields({ type: set.type, weight: toFieldText(set.weight), reps: `${set.reps}` });
        }}
      >
        <span className="set-type done">{typeMark(set.type, number)}</span>
        <span>
          <SetText values={values} />
        </span>
        {set.record && <Cup color={set.record.color} />}
      </button>
      {props.onUncheck && (
        <button
          type="button"
          className="set-check"
          aria-label={t('workout.uncheck', { number: `${number}` })}
          onClick={props.onUncheck}
        >
          ✓
        </button>
      )}
      {set.record?.form_returned && <p className="form-back">{t('workout.formBack')}</p>}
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
    <Sheet title={t('replace.title')} onClose={props.onClose}>
      <small>{t('replace.stored')}</small>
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
    </Sheet>
  );
}

/** The smallest change of weight, chosen where it is noticed: in front of the machine. */
function StepSheet(props: { item: WorkoutExercise; onSaved: () => void; onClose: () => void }) {
  const [own, setOwn] = useState('');
  const [failed, setFailed] = useState(false);
  const custom = parseNumber(own);
  const valid = custom !== null && custom > 0 && custom <= 50 && Number.isInteger(custom * 4);

  const save = async (step: number) => {
    const id = props.item.exercise_id;
    try {
      const exercise = await getExercise(id, today());
      await saveExerciseSettings(id, { ...exercise.settings, step });
      props.onSaved();
      props.onClose();
    } catch {
      setFailed(true);
    }
  };

  return (
    <Sheet title={t('step.title')} onClose={props.onClose}>
      <p className="hint">{t('step.text')}</p>
      <div className="chips">
        {STEPS.map((value) => (
          <button
            key={value}
            type="button"
            className="chip"
            aria-pressed={props.item.step === value}
            onClick={() => void save(value)}
          >
            {formatNumber(value)}
          </button>
        ))}
      </div>
      <input
        aria-label={t('step.own')}
        placeholder={t('step.own')}
        inputMode="decimal"
        value={own}
        onChange={(event) => setOwn(event.target.value)}
      />
      <button type="button" disabled={!valid} onClick={() => void save(custom!)}>
        {t('save')}
      </button>
      {failed && <p className="error">{t('workout.failed')}</p>}
    </Sheet>
  );
}

interface Offer {
  label: string;
  weight: number;
}

/** Other weights than the one filled in: after an easy workout, or after an easy set. */
function offersFor(item: WorkoutExercise): Offer[] {
  const { suggestion, adjustment } = item;
  if (adjustment?.code === 'offer_more' && adjustment.weight !== null) {
    const offers = [
      {
        label: t('workout.take', { weight: formatWeight(adjustment.weight) }),
        weight: adjustment.weight,
      },
    ];
    const bold = Number(adjustment.params.bold);
    if (bold) {
      offers.push({ label: t('offer.bold', { weight: formatWeight(bold) }), weight: bold });
    }
    return offers;
  }
  // The choice belongs to the start of the exercise.
  if (!suggestion || suggestion.weight === null || item.sets.length) return [];
  return suggestion.options.flatMap((option) => {
    const weight = formatWeight(suggestion.weight!);
    const other = formatWeight(option.weight);
    const [first, second] = {
      bold: [t('offer.careful', { weight }), t('offer.bold', { weight: other })],
      weight: [
        t('offer.reps', { reps: `${suggestion.reps_high}` }),
        t('offer.weight', { weight: other }),
      ],
      strength: [t('offer.usual', { weight }), t('offer.strength', { weight: other })],
    }[option.choice];
    return [
      { label: first, weight: suggestion.weight! },
      { label: second, weight: option.weight },
    ];
  });
}

/** More weight taken instead of more repetitions: the usual range is back at once. */
function withTakenWeight(suggestion: Suggestion, weight: number | null): Suggestion {
  const heavier = suggestion.options.find((o) => o.choice === 'weight' && o.weight === weight);
  if (!heavier) return suggestion;
  return {
    ...suggestion,
    weight: heavier.weight,
    reps_high: heavier.reps_high ?? suggestion.reps_high,
    reasons: [
      ...suggestion.reasons,
      { rule: 'double_progression', code: 'took_weight', weight: heavier.weight, params: {} },
    ],
  };
}

export function ExerciseBlock(props: Props) {
  const { workoutId, item, active, actions } = props;
  const [sheet, setSheet] = useState<'replace' | 'step' | null>(null);
  const sets = useSetQueue(workoutId, item.id, item.exercise_id);
  // The row being filled in; the first one unless the user opens another.
  const [opened, setOpened] = useState<string | null>(null);
  // A weight taken from an offer, for the sets still to do.
  const [chosen, setChosen] = useState<number | null>(null);
  const [pending, setPending] = useState<Pending[]>([]);

  const done = item.sets;
  const waiting = pending.filter((p) => !done.some((s) => s.client_key === p.key));
  const lastValues = waiting.at(-1)?.values ?? done.at(-1);
  const fallback = {
    weight:
      lastValues?.weight ?? item.suggestion?.weight ?? (item.weight_type === 'added' ? 0 : null),
    reps: lastValues?.reps ?? item.plan?.reps_low ?? 8,
  };
  const planned = active ? item.planned.slice(waiting.length) : [];
  const recorded = done.length + waiting.length;
  const count = active ? planned.length || (recorded ? 0 : 1) : 0;
  const ids = sets.queue ?? Array.from({ length: count }, (_, index) => `s${recorded + index + 1}`);
  const advice = item.suggestion && withTakenWeight(item.suggestion, chosen);
  // Until the server has the set, the next ones repeat it here: the gym may be offline.
  const sent = waiting.at(-1)?.values;
  const repeated =
    sent && item.plan?.scheme === 'straight' && (sent.type === 'work' || sent.type === 'failure')
      ? { weight: sent.weight, reps: Math.max(sent.reps, item.plan.reps_low) }
      : null;
  const working = planned.at(-1)?.weight;
  let fromPlan = 0;
  const rows = ids.map((id) => {
    const edit: Edit = sets.edits[id] ?? {};
    // A row with its own numbers takes nothing from the plan.
    const own = edit.weight !== undefined && edit.reps !== undefined;
    const base = repeated ?? planned[own ? fromPlan : fromPlan++] ?? planned.at(-1) ?? fallback;
    // An offered weight replaces the working one, not the light sets before it.
    const offered = chosen !== null && base.weight === (repeated?.weight ?? working ?? base.weight);
    // Reps done with another weight say nothing: a new one starts from the bottom.
    const anew = offered && chosen !== base.weight && item.plan;
    return {
      id,
      reserve: edit.reserve ?? null,
      fields: {
        type: edit.type ?? ('work' as const),
        weight: edit.weight ?? toFieldText(offered ? chosen : (base.weight ?? fallback.weight)),
        reps: edit.reps ?? `${anew ? item.plan!.reps_low : base.reps}`,
      },
    };
  });
  const openAt = Math.max(
    0,
    rows.findIndex((row) => row.id === opened),
  );
  const current = rows[openAt];

  const offers = offersFor(item);
  const take = (weight: number) => {
    setChosen(weight);
    sets.forgetValues();
  };
  const taken = (offer: Offer) => current?.fields.weight === toFieldText(offer.weight);
  // One offer is gone once taken; of two, the chosen one stays marked.
  const shown = offers.length === 1 && taken(offers[0]) ? [] : offers;

  const send = async (entry: Pending) => {
    setPending((list) => [...list.filter((p) => p.key !== entry.key), { ...entry, failed: false }]);
    const stored = await actions.log(entry.values, false, entry.key);
    // A stored set comes from the server from now on; kept here it would come back
    // after being deleted.
    setPending((list) =>
      stored
        ? list.filter((p) => p.key !== entry.key)
        : list.map((p) => (p.key === entry.key ? { ...p, failed: true } : p)),
    );
  };

  const log = ({ id, fields, reserve }: (typeof rows)[number]) => {
    const values = toValues(fields);
    if (!values) return;
    // The row is shown as done at once; the same key makes repeating safe.
    void send({
      key: crypto.randomUUID(),
      values: {
        ...values,
        reps_in_reserve: values.type === 'work' ? reserve : null,
        note: null,
      },
      failed: false,
    });
    // Out of the plan's order, the rows have to be remembered one by one.
    const left = sets.queue !== null || openAt > 0 ? ids.filter((row) => row !== id) : null;
    sets.drop(id, left);
    setOpened(null);
    setChosen(null);
  };

  const change = (id: string, update: Edit) => {
    // A drop set is done without a break.
    if (update.type === 'drop') actions.skipRest();
    sets.edit(id, update);
  };

  const rowProps = useDragOrder((from, to) => {
    // Different rows keep their own numbers when they change places.
    const alike = new Set(rows.map((r) => `${r.fields.weight}×${r.fields.reps}`)).size < 2;
    if (!alike) rows.forEach((r) => sets.edit(r.id, r.fields));
    setOpened(current?.id ?? null);
    sets.arrange(moved(ids, from, to));
  });

  const addSet = () => {
    const id = crypto.randomUUID();
    sets.arrange([...ids, id]);
  };

  const removeRow = (id: string) => {
    sets.drop(
      id,
      ids.filter((row) => row !== id),
    );
    setOpened(null);
  };

  /** The record is taken back, the set stays in the list with its numbers. */
  const uncheck = async (set: LoggedSet) => {
    if (!(await actions.remove(set.id))) return;
    // The rest that this record started is no longer running.
    if (set.id === done.at(-1)?.id) actions.skipRest();
    const id = crypto.randomUUID();
    sets.edit(id, {
      type: set.type,
      weight: toFieldText(set.weight),
      reps: `${set.reps}`,
      reserve: set.reps_in_reserve,
    });
    sets.arrange([id, ...ids]);
    setOpened(id);
  };

  const removeExercise = async () => {
    if (done.length && !(await confirm(t('workout.removeConfirm')))) return;
    actions.removeExercise();
  };

  const previous = item.recent[0];
  return (
    <section className="exercise" aria-label={item.name}>
      <header>
        <h2>{item.name}</h2>
        {item.replaced_name && <small>{t('workout.replaced', { name: item.replaced_name })}</small>}
      </header>

      {item.note && <p className="pinned">{item.note}</p>}
      {active && previous && (
        <p className="hint">
          {t('workout.previous', {
            sets: previous.sets.map(formatSet).join(', '),
            date: formatDate(previous.performed_on),
          })}
        </p>
      )}
      {active && advice && <SuggestionBlock suggestion={advice} history={item.recent} compact />}
      {active && item.adjustment && (
        <p className="adjust">
          {t(
            item.adjustment.code === 'offer_more' && item.adjustment.params.big
              ? 'reason.offer_more_big'
              : `reason.${item.adjustment.code}`,
            {
              low: `${item.plan?.reps_low}`,
              high: `${item.plan?.reps_high}`,
              step: formatNumber(item.step),
              weight: item.adjustment.weight === null ? '' : formatWeight(item.adjustment.weight),
            },
          )}
        </p>
      )}

      <ul className="list sets">
        {done.map((set, position) => (
          <DoneSet
            key={set.id}
            set={set}
            number={position + 1}
            item={item}
            actions={actions}
            onUncheck={active ? () => void uncheck(set) : undefined}
          />
        ))}
        {waiting.map((entry, position) => (
          <li key={entry.key}>
            <button
              type="button"
              className="set-done pending"
              disabled={!entry.failed}
              onClick={() => void send(entry)}
            >
              <span className="set-type">
                {typeMark(entry.values.type, done.length + position + 1)}
              </span>
              <span>
                <SetText values={entry.values} />
              </span>
              {entry.failed && <span className="error">{t('workout.retry')}</span>}
            </button>
          </li>
        ))}
      </ul>
      {waiting.some((p) => p.failed) && <p className="error">{t('workout.notSent')}</p>}

      {active && shown.length > 0 && (
        <div className="offers" data-coach="offers">
          {shown.map((offer) => (
            <button
              key={offer.label}
              type="button"
              aria-pressed={taken(offer)}
              onClick={() => take(offer.weight)}
            >
              {offer.label}
            </button>
          ))}
        </div>
      )}

      {current && (
        <ul className="list upcoming">
          {rows.map((row, index) => {
            const number = recorded + index + 1;
            const drag = rowProps(index);
            const weight = parseNumber(row.fields.weight);
            return index === openAt ? (
              <li
                key={row.id}
                {...drag}
                className={['entry', drag.className].filter(Boolean).join(' ')}
              >
                <SetEntry
                  number={number}
                  fields={row.fields}
                  item={item}
                  onChange={(update) => change(row.id, update)}
                />
                {props.askReserve && row.fields.type === 'work' && (
                  <Reserve
                    value={row.reserve}
                    onChange={(reserve) => change(row.id, { reserve })}
                  />
                )}
                <button
                  type="button"
                  className="log"
                  data-coach="check"
                  aria-label={t('workout.done', { number: `${number}` })}
                  disabled={!toValues(row.fields)}
                  onClick={() => log(row)}
                >
                  {t('workout.log')}
                </button>
                {(rows.length > 1 || recorded > 0) && (
                  <button type="button" className="link" onClick={() => removeRow(row.id)}>
                    {t('workout.dropRow')}
                  </button>
                )}
              </li>
            ) : (
              <li key={row.id} {...drag}>
                <button type="button" className="set-next" onClick={() => setOpened(row.id)}>
                  <span className="set-type">{typeMark(row.fields.type, number)}</span>
                  <span>
                    {weight === null ? '?' : formatWeight(weight)} × {row.fields.reps}
                  </span>
                  <span className="grip" aria-hidden="true">
                    ≡
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      )}
      {active && !current && (
        <>
          <p className="hint">{t('workout.allDone')}</p>
          {props.onNext && (
            <button type="button" className="log" onClick={props.onNext}>
              {t('workout.next')}
            </button>
          )}
        </>
      )}

      {active && (
        <div className="tools" data-coach="exercise-menu">
          <button type="button" className="secondary" onClick={addSet}>
            {t('workout.addSet')}
          </button>
          <button type="button" className="secondary" onClick={() => setSheet('replace')}>
            {t('workout.replace')}
          </button>
          <button type="button" className="secondary" onClick={() => setSheet('step')}>
            {t('workout.step', { step: formatNumber(item.step) })}
          </button>
          <button type="button" className="secondary" onClick={actions.open}>
            {t('workout.about')}
          </button>
          <button type="button" className="link danger" onClick={() => void removeExercise()}>
            {t('workout.removeExercise')}
          </button>
        </div>
      )}
      {sheet === 'replace' && (
        <ReplacePanel
          workoutId={workoutId}
          itemId={item.id}
          actions={actions}
          onClose={() => setSheet(null)}
        />
      )}
      {sheet === 'step' && (
        <StepSheet item={item} onSaved={actions.reload} onClose={() => setSheet(null)} />
      )}
    </section>
  );
}
