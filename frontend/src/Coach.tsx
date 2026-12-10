/** First run hints: one at a time, on the thing they are about, with the rest dimmed.
 * Elements opt in with data-coach="<id>"; the order here decides which comes first. */
import { useEffect, useLayoutEffect, useRef, useState } from 'react';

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
  'today-help',
  'rest',
  'offers',
  'pager',
  'check',
  'reserve',
  'set-type',
  'exercise-menu',
  'finish',
  'plan-row',
  'month',
  'search',
  'addons',
] as const;
export type Hint = (typeof HINTS)[number];

/** How often the screen is looked at; a hint appears once its target stands still. */
const LOOK_MS = 120;
const GAP = 14;

interface Box {
  top: number;
  left: number;
  width: number;
  height: number;
}

interface Found {
  hint: Hint;
  element: Element;
  box: Box;
}

/** The first unseen hint whose element is on screen. */
function find(seen: readonly string[]): Found | null {
  // An open panel covers the page: only what is on the panel can be explained.
  const root: ParentNode = document.querySelector('.backdrop') ?? document;
  for (const hint of HINTS) {
    if (seen.includes(hint)) continue;
    for (const element of root.querySelectorAll(`[data-coach="${hint}"]`)) {
      // Screens lower in the stack stay mounted but hidden: they have no boxes.
      if (element.getClientRects().length) {
        const { top, left, width, height } = element.getBoundingClientRect();
        return { hint, element, box: { top, left, width, height } };
      }
    }
  }
  return null;
}

const same = (a: Found | null, b: Found | null) =>
  a?.element === b?.element && a?.box.top === b?.box.top && a?.box.height === b?.box.height;

export function Coach({ seen, onSeen }: { seen: string[]; onSeen: (hints: string[]) => void }) {
  const [found, setFound] = useState<Found | null>(null);
  const previous = useRef<Found | null>(null);
  const card = useRef<HTMLDivElement>(null);
  const [top, setTop] = useState<number>();

  useEffect(() => {
    const look = () => {
      const next = find(seen);
      // Shown only when two looks in a row agree, so nothing jumps while a screen loads.
      if (same(previous.current, next)) {
        setFound((current) => (same(current, next) ? current : next));
      } else if (!next) {
        setFound(null);
      }
      previous.current = next;
    };
    look();
    const timer = setInterval(look, LOOK_MS);
    return () => clearInterval(timer);
  }, [seen]);

  const element = found?.element;
  const hint = found?.hint;
  useEffect(() => {
    if (!element || !hint) return;
    const { top: above, bottom } = element.getBoundingClientRect();
    if (above < 0 || bottom > window.innerHeight) {
      element.scrollIntoView?.({ block: 'center', behavior: 'smooth' });
    }
    // Doing what the hint says is as good as reading it.
    const used = (event: Event) => {
      if (element.contains(event.target as Node)) onSeen([hint]);
    };
    document.addEventListener('click', used, true);
    return () => document.removeEventListener('click', used, true);
  }, [element, hint, onSeen]);

  // The card goes under its target, above it, or over the bottom of a tall one.
  useLayoutEffect(() => {
    if (!found) return;
    const height = card.current?.offsetHeight ?? 0;
    const { box } = found;
    const below = box.top + box.height + GAP;
    const above = box.top - GAP - height;
    const fits = below + height <= window.innerHeight;
    setTop(fits ? below : above >= 0 ? above : Math.max(0, window.innerHeight - height - GAP));
  }, [found]);

  if (!found || seen.includes(found.hint)) return null;

  const { box } = found;
  return (
    <>
      <div
        key={`ring-${found.hint}`}
        className="coach-ring"
        style={{
          top: box.top - 4,
          left: box.left - 4,
          width: box.width + 8,
          height: box.height + 8,
        }}
      />
      <div
        key={found.hint}
        ref={card}
        className="coach"
        role="dialog"
        aria-label={t('coach.title')}
        style={{ top }}
      >
        <h2>{t(`coachTitle.${found.hint}`)}</h2>
        <p>{t(`coach.${found.hint}`)}</p>
        <p className="changes">{t(`coachWhy.${found.hint}`)}</p>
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
