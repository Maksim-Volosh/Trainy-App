/** The settings of a target, used by the editor and by the program view. */
import type { ProgramDefaults, Progression, Scheme, Warmup } from '../api/client';
import { Sheet } from '../components';
import { Icon } from '../icons';
import { t } from '../i18n';
import { repsFor, timedGoal, type ItemDraft, type TargetDraft } from './programDraft';

const NUMBER_FIELDS = [
  ['sets', 'program.sets'],
  ['reps_low', 'program.repsLow'],
  ['reps_high', 'program.repsHigh'],
] as const;

export function TargetFields(props: {
  value: TargetDraft;
  config: ProgramDefaults;
  onChange: (changes: Partial<TargetDraft>) => void;
  /** Sets and repetitions only: for an exercise without weight there is no scheme or step-up. */
  simple?: boolean;
  /** The scheme is left as it is: the question is only about sets and repetitions. */
  noScheme?: boolean;
}) {
  const { value, onChange } = props;
  return (
    <>
      {!props.simple && !props.noScheme && (
        <>
          <label>
            {t('program.scheme')}
            <select
              value={value.scheme}
              onChange={(event) => {
                const scheme = event.target.value as Scheme;
                onChange({ scheme, ...repsFor(scheme, props.config) });
              }}
            >
              <option value="straight">{t('scheme.straight')}</option>
              <option value="pyramid">{t('scheme.pyramid')}</option>
            </select>
          </label>
          <p className="hint">{t(`scheme.${value.scheme}.hint`)}</p>
        </>
      )}
      <div className="row">
        {NUMBER_FIELDS.map(([field, label]) => (
          <label key={field}>
            <small>{t(label)}</small>
            <input
              inputMode="numeric"
              value={value[field]}
              onChange={(event) => onChange({ [field]: event.target.value })}
            />
          </label>
        ))}
      </div>
      {!props.simple && (
        <>
          <label>
            {t('program.progression')}
            <select
              value={value.progression}
              onChange={(event) => onChange({ progression: event.target.value as Progression })}
            >
              <option value="reps">{t('progression.reps')}</option>
              <option value="every">{t('progression.every')}</option>
            </select>
          </label>
          <p className="hint">{t(`progression.${value.progression}.hint`)}</p>
        </>
      )}
    </>
  );
}

function TimedGoal(props: { item: ItemDraft; onChange: (changes: Partial<ItemDraft>) => void }) {
  const cardio = props.item.record_type === 'cardio';
  const seconds = Number(props.item.reps_low) || 0;
  const shown = cardio ? `${Math.round(seconds / 60) || ''}` : `${seconds || ''}`;
  return (
    <label>
      {t(cardio ? 'program.goalMinutes' : 'program.goalSeconds')}
      <input
        inputMode="numeric"
        value={shown}
        onChange={(event) => {
          const value = Number(event.target.value.replace(/\D/g, '')) || 0;
          props.onChange({ ...timedGoal(cardio ? value * 60 : value), custom: true });
        }}
      />
    </label>
  );
}

const isNoWeight = (item: ItemDraft) => item.record_type === 'reps' || item.record_type === 'flex';

/** Changing a number of an exercise gives it settings of its own, starting from the program's. */
function ownChange(item: ItemDraft, shared: TargetDraft, changes: Partial<ItemDraft>) {
  return item.custom ? changes : { ...shared, custom: true, ...changes };
}

/** What a card of an exercise shows when it is open: the numbers and the rest, nothing more. */
export function ExerciseFields(props: {
  item: ItemDraft;
  shared: TargetDraft;
  onChange: (changes: Partial<ItemDraft>) => void;
  onMenu: () => void;
}) {
  const { item, shared } = props;
  const timed = item.record_type === 'cardio' || item.record_type === 'time';
  // Repetitions only, or by repetitions or time: a goal only when it is asked for.
  const noWeight = isNoWeight(item);
  const shown = item.custom ? item : shared;
  return (
    <>
      {timed ? (
        <TimedGoal item={item} onChange={props.onChange} />
      ) : noWeight && !item.custom ? (
        <label className="check">
          <input
            type="checkbox"
            checked={false}
            onChange={() => props.onChange({ ...shared, custom: true })}
          />
          <span>{t('program.setGoal')}</span>
        </label>
      ) : (
        <div className="row">
          {NUMBER_FIELDS.map(([field, label]) => (
            <label key={field}>
              <small>{t(label)}</small>
              <input
                inputMode="numeric"
                value={shown[field]}
                onChange={(event) =>
                  props.onChange(ownChange(item, shared, { [field]: event.target.value }))
                }
              />
            </label>
          ))}
        </div>
      )}
      <div className="item-head">
        {!timed && (
          <label>
            {t('program.rest')}
            <input
              inputMode="numeric"
              value={item.rest}
              placeholder={t('program.restAuto')}
              onChange={(event) => props.onChange({ rest: event.target.value })}
            />
          </label>
        )}
        <button
          type="button"
          className="icon"
          aria-label={t('program.exerciseMenu')}
          aria-haspopup="dialog"
          onClick={props.onMenu}
        >
          <Icon name="more" />
        </button>
      </div>
    </>
  );
}

/** The rarer settings of an exercise and its removal, in a panel of their own. */
export function ExerciseMenu(props: {
  item: ItemDraft;
  shared: TargetDraft;
  config: ProgramDefaults;
  onChange: (changes: Partial<ItemDraft>) => void;
  /** Undefined for the last exercise of a day. */
  superset?: { on: boolean; set: (on: boolean) => void };
  onRemove: () => void;
  onClose: () => void;
}) {
  const { item, shared } = props;
  const weighted =
    !isNoWeight(item) && item.record_type !== 'cardio' && item.record_type !== 'time';
  const shown = item.custom ? item : shared;
  return (
    <Sheet title={item.name} onClose={props.onClose}>
      {weighted && (
        <>
          <label>
            {t('program.scheme')}
            <select
              value={shown.scheme}
              onChange={(event) => {
                const scheme = event.target.value as Scheme;
                props.onChange(
                  ownChange(item, shared, { scheme, ...repsFor(scheme, props.config) }),
                );
              }}
            >
              <option value="straight">{t('scheme.straight')}</option>
              <option value="pyramid">{t('scheme.pyramid')}</option>
            </select>
          </label>
          <label>
            {t('program.progression')}
            <select
              value={shown.progression}
              onChange={(event) =>
                props.onChange(
                  ownChange(item, shared, { progression: event.target.value as Progression }),
                )
              }
            >
              <option value="reps">{t('progression.reps')}</option>
              <option value="every">{t('progression.every')}</option>
            </select>
          </label>
        </>
      )}
      {weighted && (
        <label>
          {t('program.warmup')}
          <select
            value={item.warmup ?? 'full'}
            onChange={(event) =>
              props.onChange({
                warmup: event.target.value === 'full' ? null : (event.target.value as Warmup),
              })
            }
          >
            <option value="full">{t('program.warmupFull')}</option>
            <option value="one">{t('program.warmupOne')}</option>
            <option value="none">{t('program.warmupNone')}</option>
          </select>
        </label>
      )}
      <label className="check">
        <input
          type="checkbox"
          checked={item.priority === true}
          onChange={(event) => props.onChange({ priority: event.target.checked || null })}
        />
        <span>{t('program.priority')}</span>
      </label>
      {props.superset && (
        <label className="check">
          <input
            type="checkbox"
            checked={props.superset.on}
            onChange={(event) => props.superset!.set(event.target.checked)}
          />
          <span>{t('superset.pair')}</span>
        </label>
      )}
      {noWeightGoal(item) && (
        <button type="button" className="choice" onClick={() => props.onChange({ custom: false })}>
          <strong>{t('program.noGoalAction')}</strong>
        </button>
      )}
      <hr />
      <button type="button" className="choice danger" onClick={props.onRemove}>
        <strong>{t('workout.removeExercise')}</strong>
      </button>
    </Sheet>
  );
}

/** An exercise without weight that has a goal: the goal can be taken away again. */
const noWeightGoal = (item: ItemDraft) => isNoWeight(item) && item.custom;
