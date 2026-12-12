import { useState, type ReactNode } from 'react';

import type { ProfileData } from '../api/client';
import { Chips } from '../components';
import { parseNumber } from '../format';
import { options, t, type TranslationKey } from '../i18n';

type Experience = NonNullable<ProfileData['experience']>;
type Goal = NonNullable<ProfileData['goal']>;
type Sex = NonNullable<ProfileData['sex']>;

export type ProfileField = keyof ProfileData;

interface Props {
  profile: ProfileData;
  fields: readonly ProfileField[];
  onChange: (change: Partial<ProfileData>) => void;
  /** The question is already the heading above: no caption over the answer. */
  bare?: boolean;
}

const NUMBERS: Partial<Record<ProfileField, TranslationKey>> = {
  birth_year: 'profile.birthYear',
  height_cm: 'profile.height',
  body_weight: 'profile.weight',
};
const DAYS = { min: 1, max: 7 };
const MINUTES = [30, 45, 60, 90, 120];

/** A few ordered steps: one finger slides over them. Unanswered until moved. */
function Slider(props: {
  name: string;
  label: string | null;
  steps: number;
  value: number | null;
  text: (step: number) => string;
  onChange: (step: number) => void;
}) {
  const [moved, setMoved] = useState(props.value !== null);
  const step = props.value ?? 0;
  return (
    <label className="slider">
      {props.label}
      <strong className={moved ? undefined : 'hint'}>
        {moved ? props.text(step) : t('profile.slide')}
      </strong>
      <input
        type="range"
        min={0}
        max={props.steps - 1}
        step={1}
        value={step}
        aria-label={props.name}
        aria-valuetext={moved ? props.text(step) : t('profile.none')}
        onChange={(event) => {
          setMoved(true);
          props.onChange(Number(event.target.value));
        }}
        // The thumb waits at the first step: touching it without moving it answers that step.
        onClick={(event) => {
          if (moved) return;
          setMoved(true);
          props.onChange(Number(event.currentTarget.value));
        }}
      />
    </label>
  );
}

function Field(props: { label: string | null; children: ReactNode }) {
  return (
    <div className="field">
      {props.label && <span>{props.label}</span>}
      {props.children}
    </div>
  );
}

/** The questions of the questionnaire, in the profile and in the first run. */
export function ProfileForm({ profile, fields, onChange, bare }: Props) {
  const caption = (key: TranslationKey) => (bare ? null : t(key));
  return fields.map((field) => {
    if (field === 'experience') {
      const values = options<Experience>('experience');
      const index = profile.experience ? values.indexOf(profile.experience) : -1;
      return (
        <Slider
          key={field}
          name={t('profile.experience')}
          label={caption('profile.experience')}
          steps={values.length}
          value={index < 0 ? null : index}
          text={(step) => t(`experience.${values[step]}`)}
          onChange={(step) => onChange({ experience: values[step] })}
        />
      );
    }
    if (field === 'days_per_week') {
      return (
        <Slider
          key={field}
          name={t('profile.days')}
          label={caption('profile.days')}
          steps={DAYS.max - DAYS.min + 1}
          value={profile.days_per_week ? profile.days_per_week - DAYS.min : null}
          text={(step) => t('profile.daysValue', { count: `${step + DAYS.min}` })}
          onChange={(step) => onChange({ days_per_week: step + DAYS.min })}
        />
      );
    }
    if (field === 'goal') {
      return (
        <Field key={field} label={caption('profile.goal')}>
          <Chips
            name={t('profile.goal')}
            values={options<Goal>('goal')}
            selected={profile.goal ?? null}
            label={(value) => t(`goal.${value}`)}
            onSelect={(goal) => onChange({ goal })}
          />
        </Field>
      );
    }
    if (field === 'sex') {
      return (
        <Field key={field} label={caption('profile.sex')}>
          <Chips
            name={t('profile.sex')}
            values={options<Sex>('sex')}
            selected={profile.sex ?? null}
            label={(value) => t(`sex.${value}`)}
            onSelect={(sex) => onChange({ sex })}
          />
        </Field>
      );
    }
    if (field === 'minutes') {
      return (
        <Field key={field} label={caption('profile.minutes')}>
          <Chips
            name={t('profile.minutes')}
            values={MINUTES}
            selected={profile.minutes ?? null}
            label={(value) => t('profile.minutesValue', { count: `${value}` })}
            onSelect={(minutes) => onChange({ minutes })}
          />
          {!bare && <p className="hint">{t('profile.minutesHint')}</p>}
        </Field>
      );
    }
    const label = NUMBERS[field];
    if (!label) return null;
    return (
      <label key={field}>
        {t(label)}
        <input
          inputMode="decimal"
          defaultValue={profile[field]?.toString() ?? ''}
          onChange={(event) => onChange({ [field]: parseNumber(event.target.value) })}
        />
      </label>
    );
  });
}
