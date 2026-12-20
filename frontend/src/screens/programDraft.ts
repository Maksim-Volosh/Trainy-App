/** The program being edited: numbers are text so a field can be empty while typing. */
import type {
  Program,
  RecordType,
  ProgramDefaults,
  ProgramRequest,
  Progression,
  Schedule,
  Scheme,
  Warmup,
} from '../api/client';

export interface TargetDraft {
  scheme: Scheme;
  progression: Progression;
  sets: string;
  reps_low: string;
  reps_high: string;
}

export interface ItemDraft extends TargetDraft {
  key: number;
  exercise_id: number;
  name: string;
  slug?: string | null; // of a library exercise, for the thumbnail
  record_type?: RecordType; // time and cardio have a goal in time instead of reps
  rest: string;
  /** Without own settings the program's are used, and the fields here are ignored. */
  custom: boolean;
  priority: boolean | null; // kept when time is short; null decides by itself
  superset: number | null; // the same number for the two of a pair
  warmup: Warmup | null; // null: the full warm-up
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
  defaults: TargetDraft;
  days: DayDraft[];
}

let lastKey = 0;
/** Identifies rows of the editor while they are moved around. */
export const newKey = () => ++lastKey;

export function repsFor(scheme: Scheme, config: ProgramDefaults) {
  const range = scheme === 'pyramid' ? config.heavy_reps : config.reps;
  return { reps_low: `${range.low}`, reps_high: `${range.high}` };
}

/** The goal of a time or cardio exercise: one set of this many seconds. */
export const timedGoal = (seconds: number) => ({
  scheme: 'straight' as const,
  sets: '1',
  reps_low: `${seconds}`,
  reps_high: `${seconds}`,
});

export const isPairedWithNext = (items: ItemDraft[], index: number) =>
  items[index].superset !== null && items[index + 1]?.superset === items[index].superset;

/** Pairs the exercise with the next one, or splits them; earlier pairs of both end. */
export function pairWithNext(items: ItemDraft[], index: number, on: boolean): ItemDraft[] {
  const two = [items[index], items[index + 1]];
  const old = two.map((item) => item.superset).filter((group) => group !== null);
  const group = on ? Math.max(0, ...items.map((item) => item.superset ?? 0)) + 1 : null;
  return items.map((item) => {
    if (two.includes(item)) return { ...item, superset: group };
    return old.includes(item.superset!) ? { ...item, superset: null } : item;
  });
}

export function emptyDraft(config: ProgramDefaults): Draft {
  return {
    id: null,
    is_active: false,
    name: '',
    schedule: 'weekdays',
    defaults: {
      scheme: 'straight',
      progression: 'reps',
      sets: `${config.sets}`,
      ...repsFor('straight', config),
    },
    days: [],
  };
}

function toTarget(target: Program['defaults']): TargetDraft {
  return {
    scheme: target.scheme,
    progression: target.progression,
    sets: `${target.sets}`,
    reps_low: `${target.reps_low}`,
    reps_high: `${target.reps_high}`,
  };
}

export function toDraft(program: Program): Draft {
  return {
    id: program.id,
    is_active: program.is_active,
    name: program.name,
    // Every program goes by weekdays; an old one in a loop gets its days when saved.
    schedule: 'weekdays',
    defaults: toTarget(program.defaults),
    days: program.days.map((day) => ({
      key: newKey(),
      id: day.id,
      name: day.name,
      weekdays: day.weekdays,
      items: day.exercises.map((item) => ({
        ...toTarget(item),
        key: newKey(),
        exercise_id: item.exercise_id,
        name: item.name,
        slug: item.slug ?? null,
        record_type: item.record_type ?? 'weighted',
        rest: item.rest_seconds === null ? '' : `${item.rest_seconds}`,
        custom: item.custom,
        priority: item.priority ?? null,
        superset: item.superset_group ?? null,
        warmup: item.warmup ?? null,
      })),
    })),
  };
}

function fromTarget(target: TargetDraft) {
  return {
    scheme: target.scheme,
    progression: target.progression,
    sets: Number(target.sets),
    reps_low: Number(target.reps_low),
    reps_high: Number(target.reps_high),
  };
}

export function toRequest(draft: Draft): ProgramRequest {
  return {
    name: draft.name.trim(),
    schedule: draft.schedule,
    defaults: fromTarget(draft.defaults),
    days: draft.days.map((day) => ({
      id: day.id,
      name: day.name.trim(),
      weekdays: day.weekdays,
      exercises: day.items.map((item) => ({
        ...fromTarget(item.custom ? item : draft.defaults),
        exercise_id: item.exercise_id,
        rest_seconds: item.rest.trim() === '' ? null : Number(item.rest),
        custom: item.custom,
        priority: item.priority,
        superset_group: item.superset,
        warmup: item.warmup,
      })),
    })),
  };
}
