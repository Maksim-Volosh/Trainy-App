/** Hints with an arrow: one at a time, on the thing they are about, when it first appears.
 * Elements opt in with data-coach="<id>"; the order here decides which comes first. */
import { useEffect, useState } from 'react';

import { t } from './i18n';

export const HINTS = [
  'create-program',
  'new-program',
  'program-name',
  'add-day',
  'add-exercise',
  'save-program',
  'today-row',
  'start',
  'check',
  'rest',
  'set-type',
  'exercise-menu',
  'finish',
  'plan-row',
  'month',
  'search',
  'addons',
] as const;
export type Hint = (typeof HINTS)[number];

interface Found {
  hint: Hint;
  element: Element;
  box: DOMRect;
}

/** The first unseen hint whose element is on screen. */
function find(seen: readonly string[]): Found | null {
  for (const hint of HINTS) {
    if (seen.includes(hint)) continue;
    for (const element of document.querySelectorAll(`[data-coach="${hint}"]`)) {
      // Screens lower in the stack stay mounted but hidden: they have no boxes.
      if (element.getClientRects().length) {
        return { hint, element, box: element.getBoundingClientRect() };
      }
    }
  }
  return null;
}

const same = (a: Found | null, b: Found | null) =>
  a?.element === b?.element && a?.box.top === b?.box.top && a?.box.left === b?.box.left;

export function Coach({ seen, onSeen }: { seen: string[]; onSeen: (hints: string[]) => void }) {
  const [found, setFound] = useState<Found | null>(null);

  useEffect(() => {
    const look = () => {
      const next = find(seen);
      setFound((current) => (same(current, next) ? current : next));
    };
    // Screens load and scroll on their own; looking now and then covers all of it.
    const timer = setInterval(look, 300);
    window.addEventListener('scroll', look, true);
    return () => {
      clearInterval(timer);
      window.removeEventListener('scroll', look, true);
    };
  }, [seen]);

  const element = found?.element;
  const hint = found?.hint;
  useEffect(() => {
    if (!element || !hint) return;
    element.scrollIntoView?.({ block: 'center' });
    // Doing what the hint says is as good as reading it.
    const used = (event: Event) => {
      if (element.contains(event.target as Node)) onSeen([hint]);
    };
    document.addEventListener('click', used, true);
    return () => document.removeEventListener('click', used, true);
  }, [element, hint, onSeen]);

  if (!found || seen.includes(found.hint)) return null;

  const { box } = found;
  const below = box.top + box.height / 2 < window.innerHeight / 2;
  const arrow = Math.min(Math.max(box.left + box.width / 2, 28), window.innerWidth - 28);
  return (
    <>
      <div
        className="coach-ring"
        style={{
          top: box.top - 4,
          left: box.left - 4,
          width: box.width + 8,
          height: box.height + 8,
        }}
      />
      <div
        className={below ? 'coach below' : 'coach above'}
        role="dialog"
        aria-label={t('coach.title')}
        style={below ? { top: box.bottom + 16 } : { bottom: window.innerHeight - box.top + 16 }}
      >
        <span className="coach-arrow" style={{ left: arrow - 12 - 8 }} />
        <p>{t(`coach.${found.hint}`)}</p>
        <div className="row">
          <button type="button" onClick={() => onSeen([found.hint])}>
            {t('coach.ok')}
          </button>
          <button type="button" className="link" onClick={() => onSeen([...HINTS])}>
            {t('coach.off')}
          </button>
        </div>
      </div>
    </>
  );
}
