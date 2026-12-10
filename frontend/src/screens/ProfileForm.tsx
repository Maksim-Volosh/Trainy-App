import type { ProfileData } from '../api/client';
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
}

const NUMBERS: Partial<Record<ProfileField, TranslationKey>> = {
  minutes: 'profile.minutes',
  birth_year: 'profile.birthYear',
  height_cm: 'profile.height',
  body_weight: 'profile.weight',
};
const DAYS = [2, 3, 4, 5, 6];

function Choice(props: {
  label: string;
  value: string | number | null | undefined;
  options: { value: string; label: string }[];
  onChange: (value: string) => void;
}) {
  return (
    <label>
      {props.label}
      <select value={props.value ?? ''} onChange={(event) => props.onChange(event.target.value)}>
        <option value="">{t('profile.none')}</option>
        {props.options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  );
}

/** The questions of the questionnaire, in the profile and in the first run. */
export function ProfileForm({ profile, fields, onChange }: Props) {
  return fields.map((field) => {
    if (field === 'experience') {
      return (
        <Choice
          key={field}
          label={t('profile.experience')}
          value={profile.experience}
          options={options<Experience>('experience').map((value) => ({
            value,
            label: t(`experience.${value}`),
          }))}
          onChange={(value) => onChange({ experience: (value || null) as Experience | null })}
        />
      );
    }
    if (field === 'goal') {
      return (
        <Choice
          key={field}
          label={t('profile.goal')}
          value={profile.goal}
          options={options<Goal>('goal').map((value) => ({ value, label: t(`goal.${value}`) }))}
          onChange={(value) => onChange({ goal: (value || null) as Goal | null })}
        />
      );
    }
    if (field === 'sex') {
      return (
        <Choice
          key={field}
          label={t('profile.sex')}
          value={profile.sex}
          options={options<Sex>('sex').map((value) => ({ value, label: t(`sex.${value}`) }))}
          onChange={(value) => onChange({ sex: (value || null) as Sex | null })}
        />
      );
    }
    if (field === 'days_per_week') {
      return (
        <Choice
          key={field}
          label={t('profile.days')}
          value={profile.days_per_week}
          options={DAYS.map((value) => ({ value: `${value}`, label: `${value}` }))}
          onChange={(value) => onChange({ days_per_week: value ? Number(value) : null })}
        />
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
