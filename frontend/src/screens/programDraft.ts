/** The program being edited: numbers are text so a field can be empty while typing. */
import type { Program, ProgramRequest, Schedule, Scheme } from '../api/client';

export interface ItemDraft {
  key: number;
  exercise_id: number;
  name: string;
  scheme: Scheme;
  sets: string;
  reps_low: string;
  reps_high: string;
  rest: string;
}

export interface DayDraft {
  key: number;
  id: number | null;
  name: string;
  weekdays: number[];
  items: ItemDraft[];
}

export interface Draft {
  id: number | null;
  is_active: boolean;
  name: string;
  schedule: Schedule;
  days: DayDraft[];
}

let lastKey = 0;
/** Identifies rows of the editor while they are moved around. */
export const newKey = () => ++lastKey;

export const emptyDraft: Draft = {
  id: null,
  is_active: false,
  name: '',
  schedule: 'rotation',
  days: [],
};

export function toDraft(program: Program): Draft {
  return {
    id: program.id,
    is_active: program.is_active,
    name: program.name,
    schedule: program.schedule,
    days: program.days.map((day) => ({
      key: newKey(),
      id: day.id,
      name: day.name,
      weekdays: day.weekdays,
      items: day.exercises.map((item) => ({
        key: newKey(),
        exercise_id: item.exercise_id,
        name: item.name,
        scheme: item.scheme,
        sets: `${item.sets}`,
        reps_low: `${item.reps_low}`,
        reps_high: `${item.reps_high}`,
        rest: item.rest_seconds === null ? '' : `${item.rest_seconds}`,
      })),
    })),
  };
}

export function toRequest(draft: Draft): ProgramRequest {
  return {
    name: draft.name.trim(),
    schedule: draft.schedule,
    days: draft.days.map((day) => ({
      id: day.id,
      name: day.name.trim(),
      weekdays: draft.schedule === 'weekdays' ? day.weekdays : [],
      exercises: day.items.map((item) => ({
        exercise_id: item.exercise_id,
        scheme: item.scheme,
        sets: Number(item.sets),
        reps_low: Number(item.reps_low),
        reps_high: Number(item.reps_high),
        rest_seconds: item.rest.trim() === '' ? null : Number(item.rest),
      })),
    })),
  };
}

export function move<T>(list: T[], index: number, shift: number): T[] {
  const target = index + shift;
  if (target < 0 || target >= list.length) return list;
  const result = [...list];
  [result[index], result[target]] = [result[target], result[index]];
  return result;
}
