import { useCallback, useEffect, useState } from 'react';

import { getCoachSettings, saveCoachSettings } from '../api/client';

/** Marks of the knowledge base live in the coach settings: `lessons_read` (ids; `card` = the card on Today is closed). */
export function useLessons(version = 0) {
  // null while unknown; a failed read counts as "nothing read", never blocks a screen.
  const [read, setRead] = useState<string[] | null>(null);

  useEffect(() => {
    let alive = true;
    getCoachSettings().then(
      (coach) => alive && setRead(Array.isArray(coach?.lessons_read) ? coach.lessons_read : []),
      () => alive && setRead([]),
    );
    return () => {
      alive = false;
    };
  }, [version]);

  const mark = useCallback(async (id: string) => {
    setRead((current) => (current?.includes(id) ? current : [...(current ?? []), id]));
    try {
      const coach = await getCoachSettings();
      const list = Array.isArray(coach.lessons_read) ? coach.lessons_read : [];
      if (list.includes(id)) return;
      await saveCoachSettings({ ...coach, lessons_read: [...list, id] });
    } catch {
      // The mark stays on this screen only; it is not worth an error.
    }
  }, []);

  return { read, mark };
}
