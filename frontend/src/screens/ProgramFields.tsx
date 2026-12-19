/** The settings of a target, used by the editor and by the program view. */
import type { ProgramDefaults, Progression, Scheme } from '../api/client';
import { formatTarget } from './programFormat';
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

export function ExerciseSettings(props: {
  item: ItemDraft;
  shared: TargetDraft;
  config: ProgramDefaults;
  onChange: (changes: Partial<ItemDraft>) => void;
}) {
  const { item, shared } = props;
  const timed = item.record_type === 'cardio' || item.record_type === 'time';
  // Repetitions only, or by repetitions or time: a goal only when it is asked for.
  const noWeight = item.record_type === 'reps' || item.record_type === 'flex';
  return (
    <>
      {timed ? (
        <TimedGoal item={item} onChange={props.onChange} />
      ) : (
        <>
          <label className="check">
            <input
              type="checkbox"
              checked={item.custom}
              // Own settings start from what the exercise had until now.
              onChange={(event) =>
                props.onChange(
                  event.target.checked ? { ...shared, custom: true } : { custom: false },
                )
              }
            />
            <span>{t(noWeight ? 'program.setGoal' : 'program.custom')}</span>
          </label>
          {item.custom ? (
            <TargetFields
              value={item}
              config={props.config}
              onChange={props.onChange}
              simple={noWeight}
            />
          ) : noWeight ? (
            <p className="hint">{t('program.noGoal')}</p>
          ) : (
            <p className="hint">{t('program.asShared', { target: formatTarget(shared) })}</p>
          )}
          <label>
            {t('program.rest')}
            <input
              inputMode="numeric"
              value={item.rest}
              placeholder={t('program.restAuto')}
              onChange={(event) => props.onChange({ rest: event.target.value })}
            />
          </label>
        </>
      )}
      <label className="check">
        <input
          type="checkbox"
          checked={item.priority === true}
          onChange={(event) => props.onChange({ priority: event.target.checked || null })}
        />
        <span>
          {t('program.priority')}
          <small>{t('program.priorityHint')}</small>
        </span>
      </label>
    </>
  );
}
