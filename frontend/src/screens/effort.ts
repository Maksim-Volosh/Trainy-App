/** How hard to go is explained in the first workouts with each exercise, then no more. */

const KEY = 'trainy.effort';
const WORKOUTS = 3;

function stored(): Record<string, number[]> {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '{}') as Record<string, number[]>;
  } catch {
    return {};
  }
}

/** Whether to explain it now; a workout, when given, is remembered as one of the first. */
export function teachesEffort(exerciseId: number, workoutId?: number): boolean {
  const all = stored();
  const told = all[exerciseId] ?? [];
  if (workoutId !== undefined && told.includes(workoutId)) return true;
  if (told.length >= WORKOUTS) return false;
  if (workoutId !== undefined) {
    try {
      localStorage.setItem(KEY, JSON.stringify({ ...all, [exerciseId]: [...told, workoutId] }));
    } catch {
      // Storage is full or closed: it is explained once more next time.
    }
  }
  return true;
}
