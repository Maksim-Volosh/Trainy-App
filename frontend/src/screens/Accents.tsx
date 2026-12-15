/** The big muscle groups to improve first: at most two, picked by the person. */
import { type MuscleGroup } from '../api/client';
import { t, type TranslationKey } from '../i18n';

export const GROUPS: MuscleGroup[] = [
  'chest',
  'back',
  'shoulders',
  'arms',
  'legs',
  'glutes',
  'abs',
];
export const MAX_ACCENTS = 2;

export const groupName = (group: MuscleGroup) => t(`accents.group.${group}` as TranslationKey);

export function AccentChips({
  value,
  onChange,
}: {
  value: MuscleGroup[];
  onChange: (value: MuscleGroup[]) => void;
}) {
  const full = value.length >= MAX_ACCENTS;
  return (
    <>
      <div className="chips" role="group" aria-label={t('accents.title')}>
        {GROUPS.map((group) => {
          const on = value.includes(group);
          return (
            <button
              key={group}
              type="button"
              className="chip"
              aria-pressed={on}
              disabled={full && !on}
              onClick={() => onChange(on ? value.filter((g) => g !== group) : [...value, group])}
            >
              {groupName(group)}
            </button>
          );
        })}
      </div>
      {full && <p className="hint">{t('accents.max')}</p>}
    </>
  );
}
