import type { ReactNode } from 'react';

import type { ProfileData } from '../api/client';
import { Chips } from '../components';
import { parseNumber, weightText } from '../format';
import { fromDisplay } from '../units';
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
const DAYS = [1, 2, 3, 4, 5, 6, 7];
const MINUTES = [30, 45, 60, 90, 120];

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
      return (
        <Field key={field} label={caption('profile.experience')}>
          <Chips
            name={t('profile.experience')}
            layout="stack"
            values={options<Experience>('experience')}
            selected={profile.experience ?? null}
            label={(value) => t(`experience.${value}`)}
            onSelect={(experience) => onChange({ experience })}
          />
        </Field>
      );
    }
    if (field === 'days_per_week') {
      return (
        <Field key={field} label={caption('profile.days')}>
          <Chips
            name={t('profile.days')}
            layout={7}
            values={DAYS}
            selected={profile.days_per_week ?? null}
            label={(value) => `${value}`}
            onSelect={(days_per_week) => onChange({ days_per_week })}
          />
        </Field>
      );
    }
    if (field === 'goal') {
      return (
        <Field key={field} label={caption('profile.goal')}>
          <Chips
            name={t('profile.goal')}
            layout="stack"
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
            layout={3}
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
            layout={5}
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
          defaultValue={
            profile[field] == null
              ? ''
              : field === 'body_weight'
                ? weightText(profile[field])
                : profile[field].toString()
          }
          onChange={(event) => {
            const typed = parseNumber(event.target.value);
            onChange({
              [field]: field === 'body_weight' && typed !== null ? fromDisplay(typed) : typed,
            });
          }}
        />
      </label>
    );
  });
}
