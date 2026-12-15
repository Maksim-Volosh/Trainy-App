import { useContext, useState } from 'react';

import type { SetType, WorkoutExercise } from '../api/client';
import { Sheet } from '../components';
import { formatNumber, parseNumber, weightText } from '../format';
import { fromDisplay, toDisplay } from '../units';
import { t } from '../i18n';
import { GymContext, plateLine } from './plates';
import { Icon } from '../icons';

export interface Fields {
  type: SetType;
  weight: string;
  reps: string;
}

const TYPES: SetType[] = ['work', 'warmup', 'drop', 'failure'];
const TYPE_MARKS: Record<SetType, string> = { work: '', warmup: 'Р', drop: 'Д', failure: 'М' };

export function typeMark(type: SetType, number: number): string {
  return TYPE_MARKS[type] || `${number}`;
}

/** A weight in kilograms as the text of the weight field. */
export const toFieldText = (value: number | null) => (value === null ? '' : weightText(value));

/** The weight typed into the field, in kilograms; null when it is not a number. */
export function fieldKg(text: string): number | null {
  const typed = parseNumber(text);
  return typed === null ? null : fromDisplay(typed);
}

/** What the number in the weight field means for this exercise. */
export function weightCaption(item: WorkoutExercise): string {
  if (item.weight_type === 'assisted') return t('weightCaption.assisted');
  if (item.weight_type === 'added') return t('weightCaption.added');
  if (item.weight_type === 'per_dumbbell') return t('weightCaption.dumbbell');
  return item.equipment === 'barbell' || item.equipment === 'smith'
    ? t('weightCaption.barbell')
    : t('weightCaption.kg');
}

export function Stepper(props: {
  label: string;
  caption: string;
  value: string;
  step: number;
  min: number;
  mode: 'decimal' | 'numeric';
  onChange: (value: string) => void;
}) {
  const move = (direction: number) => {
    const next = (parseNumber(props.value) ?? 0) + direction * props.step;
    props.onChange(formatNumber(Math.max(props.min, Math.round(next * 100) / 100)));
  };
  return (
    <div>
      <small className="caption">{props.caption}</small>
      <div className="stepper">
        <input
          aria-label={props.label}
          inputMode={props.mode}
          value={props.value}
          onFocus={(event) => event.target.select()}
          onChange={(event) => props.onChange(event.target.value)}
        />
        <button
          type="button"
          aria-label={t('workout.less', { what: props.label })}
          onClick={() => move(-1)}
        >
          <Icon name="minus" />
        </button>
        <button
          type="button"
          aria-label={t('workout.more', { what: props.label })}
          onClick={() => move(1)}
        >
          <Icon name="plus" />
        </button>
      </div>
    </div>
  );
}

interface Props {
  number: number;
  fields: Fields;
  item: WorkoutExercise;
  onChange: (fields: Partial<Fields>) => void;
  /** Takes this set off the plan; absent where there is nothing to take off. */
  onDrop?: () => void;
}

/** The type of a set and the two big steppers; the button that records comes from the caller. */
export function SetEntry({ number, fields, item, onChange, onDrop }: Props) {
  const [choosing, setChoosing] = useState(false);
  const gym = useContext(GymContext);
  const weight = fieldKg(fields.weight);
  const plates =
    gym && weight !== null && item.equipment === 'barbell' && item.weight_type === 'total'
      ? plateLine(weight, gym)
      : null;
  return (
    <>
      <div className="entry-head">
        <strong>{t('workout.set', { number: `${number}` })}</strong>
        <button
          type="button"
          className="type-pick"
          data-coach="set-type"
          aria-haspopup="dialog"
          onClick={() => setChoosing(true)}
        >
          {t(`setType.${fields.type}`)}
          <Icon name="chevronDown" />
        </button>
        {onDrop && (
          <button
            type="button"
            className="icon drop"
            aria-label={t('workout.dropRow')}
            onClick={onDrop}
          >
            <Icon name="close" />
          </button>
        )}
      </div>
      <div className="steppers">
        <Stepper
          label={t('workout.weight')}
          caption={weightCaption(item)}
          value={fields.weight}
          step={Math.round(toDisplay(item.step) * 100) / 100}
          // Assisted exercises have a negative weight.
          min={item.weight_type === 'assisted' ? -1000 : 0}
          mode="decimal"
          onChange={(weight) => onChange({ weight })}
        />
        <Stepper
          label={t('workout.reps')}
          caption={t('workout.reps')}
          value={fields.reps}
          step={1}
          min={0}
          mode="numeric"
          onChange={(reps) => onChange({ reps })}
        />
      </div>
      {plates && <p className="hint">{plates}</p>}
      {choosing && (
        <Sheet title={t('workout.typeTitle')} onClose={() => setChoosing(false)}>
          {TYPES.map((type) => (
            <button
              key={type}
              type="button"
              className="choice"
              aria-pressed={fields.type === type}
              onClick={() => {
                onChange({ type });
                setChoosing(false);
              }}
            >
              <strong>{t(`setType.${type}`)}</strong>
              <small>{t(`setTypeHint.${type}`)}</small>
            </button>
          ))}
        </Sheet>
      )}
    </>
  );
}
