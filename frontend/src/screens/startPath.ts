import type { PathStepId } from '../api/client';
import type { TranslationKey } from '../i18n';

/** The ids of the steps in the order of the list; the texts live under `path.<id>.*`. */
export const STEP_IDS: PathStepId[] = [
  'hello',
  'profile',
  'program',
  'history',
  'icon',
  'first_workout',
  'article',
  'second_workout',
  'reminder',
  'review',
];

export const titleKey = (id: PathStepId) => `path.${id}.title` as TranslationKey;
export const gainKey = (id: PathStepId) => `path.${id}.gain` as TranslationKey;
