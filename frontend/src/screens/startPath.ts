import type { PathStepId, StartPath } from '../api/client';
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
export const doneKey = (id: PathStepId) => `path.${id}.done` as TranslationKey;

/** Steps that have a button of their own; the workouts are started by the button below the card. */
export const ACTION_STEPS: PathStepId[] = [
  'profile',
  'program',
  'history',
  'icon',
  'article',
  'reminder',
];

export const hasAction = (id: PathStepId) => ACTION_STEPS.includes(id);

/** The steps the user may put off: everything with an action. */
export const canSkip = (id: PathStepId) => hasAction(id);

export function stateOf(path: StartPath, id: PathStepId) {
  return path.steps.find((step) => step.id === id)?.state;
}
