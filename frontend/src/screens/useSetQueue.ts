/** The sets still to do, as the user arranged them; kept on the phone until recorded. */

import { useEffect, useState } from 'react';

import type { Fields } from './SetRow';

/** What the user changed in a row; the rest follows the suggestion. */
export type Edit = Partial<Fields> & {
  reserve?: number | null;
  /** The place of this row in the plan, once the rows have been added, taken away or moved. */
  slot?: number;
};

interface Stored {
  /** The rows in the user's order; null while the order of the plan stands. */
  queue: string[] | null;
  edits: Record<string, Edit>;
}

const PREFIX = 'trainy.sets.';
const EMPTY: Stored = { queue: null, edits: {} };

function read(key: string): Stored {
  try {
    return { ...EMPTY, ...JSON.parse(localStorage.getItem(key) ?? '{}') };
  } catch {
    return EMPTY;
  }
}

export function useSetQueue(workoutId: number, itemId: number, exerciseId: number) {
  const key = `${PREFIX}${workoutId}.${itemId}.${exerciseId}`;
  const [stored, setStored] = useState(() => read(key));
  useEffect(() => {
    try {
      // Rows of earlier workouts are of no use to anyone.
      Object.keys(localStorage)
        .filter((k) => k.startsWith(PREFIX) && !k.startsWith(`${PREFIX}${workoutId}.`))
        .forEach((k) => localStorage.removeItem(k));
      if (stored.queue === null && !Object.keys(stored.edits).length) localStorage.removeItem(key);
      else localStorage.setItem(key, JSON.stringify(stored));
    } catch {
      // Without storage the order lasts until the app is closed.
    }
  }, [key, workoutId, stored]);

  return {
    ...stored,
    arrange: (queue: string[]) => setStored((s) => ({ ...s, queue })),
    edit: (id: string, change: Edit) =>
      setStored((s) => ({ ...s, edits: { ...s.edits, [id]: { ...s.edits[id], ...change } } })),
    /** A recorded or removed row is gone, with what was typed into it. */
    drop: (id: string, queue: string[] | null) =>
      setStored((s) => {
        const edits = { ...s.edits };
        delete edits[id];
        return { queue, edits };
      }),
    forgetValues: () =>
      setStored((s) => ({
        ...s,
        edits: Object.fromEntries(
          Object.entries(s.edits).map(([id, { type, reserve, slot }]) => [
            id,
            { type, reserve, slot },
          ]),
        ),
      })),
  };
}
