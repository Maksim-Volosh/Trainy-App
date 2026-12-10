import type { SetType } from '../api/client';
import { formatNumber, parseNumber } from '../format';
import { t } from '../i18n';

export interface Fields {
  type: SetType;
  weight: string;
  reps: string;
}

const TYPES: SetType[] = ['work', 'warmup', 'drop', 'failure'];
const TYPE_MARKS: Record<SetType, string> = { work: '', warmup: 'Р', drop: 'Д', failure: 'О' };
const TYPE_NAMES: Record<SetType, string> = {
  work: 'рабочий',
  warmup: 'разминка',
  drop: 'дропсет',
  failure: 'отказ',
};

export function typeMark(type: SetType, number: number): string {
  return TYPE_MARKS[type] || `${number}`;
}

export const toFieldText = (value: number | null) => (value === null ? '' : formatNumber(value));

function Stepper(props: {
  label: string;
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
    <div className="stepper">
      <button
        type="button"
        aria-label={t('workout.less', { what: props.label })}
        onClick={() => move(-1)}
      >
        −
      </button>
      <input
        aria-label={props.label}
        inputMode={props.mode}
        value={props.value}
        onFocus={(event) => event.target.select()}
        onChange={(event) => props.onChange(event.target.value)}
      />
      <button
        type="button"
        aria-label={t('workout.more', { what: props.label })}
        onClick={() => move(1)}
      >
        +
      </button>
    </div>
  );
}

interface Props {
  number: number;
  fields: Fields;
  step: number;
  /** Assisted exercises have a negative weight. */
  minWeight: number;
  onChange: (fields: Partial<Fields>) => void;
}

/** The type mark and the two steppers; the buttons after them come from the caller. */
export function SetRow({ number, fields, step, minWeight, onChange }: Props) {
  const next = TYPES[(TYPES.indexOf(fields.type) + 1) % TYPES.length];
  return (
    <>
      <button
        type="button"
        data-coach="set-type"
        className="set-type"
        aria-label={t('workout.type', { number: `${number}`, type: TYPE_NAMES[fields.type] })}
        onClick={() => onChange({ type: next })}
      >
        {typeMark(fields.type, number)}
      </button>
      <Stepper
        label={t('workout.weight')}
        value={fields.weight}
        step={step}
        min={minWeight}
        mode="decimal"
        onChange={(weight) => onChange({ weight })}
      />
      <Stepper
        label={t('workout.reps')}
        value={fields.reps}
        step={1}
        min={0}
        mode="numeric"
        onChange={(reps) => onChange({ reps })}
      />
    </>
  );
}
