/** First run hints: one at a time, on the thing they are about, with the rest dimmed.
 * Elements opt in with data-coach="<id>"; the order here decides which comes first.
 *
 * A hint is shown only for a target that is whole on the screen and not covered by anything
 * (the tab bar, a panel), and only after it has stood still for a moment: the page is never
 * scrolled for a hint, the hint waits until the person gets to the thing. */
import { useEffect, useLayoutEffect, useRef, useState } from 'react';

import { t } from './i18n';

export const HINTS = [
  'create-program',
  'new-program',
  'program-name',
  'add-exercise',
  'add-day',
  'save-program',
  'today-row',
  'short-time',
  'body-weight',
  'start',
  'rest',
  'offers',
  'pager',
  'check',
  'why',
  'reserve',
  'set-type',
  'exercise-menu',
  'finish',
  'cups',
  'plan-row',
  'month',
  'search',
  'progress',
  'status',
  'chart',
  'plateau',
  'week-bar',
  'catalog',
  'knowledge',
  'profile-gym',
  'profile-import',
  'addons',
  // Last: the help is not a step of the way, and jumping to the corner breaks the story.
  'today-help',
] as const;
export type Hint = (typeof HINTS)[number];

/** How often the screen is looked at. */
const LOOK_MS = 120;
/** A target has to stand whole in view this long before its hint appears: scrolling past is not
 * stopping at it. */
const SETTLE_MS = 500;
const GAP = 14;
/** Space kept free at the edges of the screen. */
const EDGE = 16;

/** The place of the target on the screen. */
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

/** Telegram's own buttons cover the top of the page in full screen. */
function topInset(): number {
  const style = getComputedStyle(document.documentElement);
  const value = (name: string) => parseFloat(style.getPropertyValue(name)) || 0;
  return value('--tg-safe-area-inset-top') + value('--tg-content-safe-area-inset-top');
}

/** Whole on the screen and not under something else (the tab bar, a panel, a menu). */
function shown(element: Element, rect: DOMRect): boolean {
  const top = topInset();
  const room = window.innerHeight - top;
  // A target taller than most of the screen is judged by its upper part.
  const tall = rect.height > room * 0.7;
  if (rect.top < top - 1 || rect.left < -1 || rect.right > window.innerWidth + 1) return false;
  if (tall ? rect.top > window.innerHeight * 0.6 : rect.bottom > window.innerHeight + 1)
    return false;
  if (typeof document.elementFromPoint !== 'function') return true;
  // Not the corners: a rounded button has the page behind its corners. The middle line and
  // the top and bottom of the middle show whether the target is covered, by a bar or a panel.
  const middle = rect.left + rect.width / 2;
  const level = rect.top + rect.height / 2;
  const upper = tall ? rect.top + 8 : rect.top + rect.height * 0.2;
  const lower = tall ? rect.top + 8 : rect.bottom - rect.height * 0.2;
  const points = [
    [middle, level],
    [middle, upper],
    [middle, lower],
    [rect.left + rect.width * 0.25, level],
    [rect.left + rect.width * 0.75, level],
  ];
  return points.every(([x, y]) => {
    const hit = document.elementFromPoint(x, y);
    // The card of the hint itself is not a cover.
    return !hit || element.contains(hit) || !!hit.closest('.coach');
  });
}

/** The unseen hint whose element is whole on the screen and highest up. */
function find(seen: readonly string[]): Found | null {
  // An open panel covers the page: only what is on the panel can be explained.
  const root: ParentNode = document.querySelector('.backdrop') ?? document;
  // While a screen is still loading, whatever is already there (the help button) is not the
  // first step of the story: nothing is shown until the content has come.
  for (const loading of root.querySelectorAll('[aria-busy="true"]')) {
    if (loading.getClientRects().length) return null;
  }
  // Everything that is whole in view, then the topmost first: the hints go down the screen. The
  // help is not a step of the way and comes last; at the same height the order of the list holds.
  const found: Found[] = [];
  for (const hint of HINTS) {
    if (seen.includes(hint)) continue;
    for (const element of root.querySelectorAll(`[data-coach="${hint}"]`)) {
      // Screens lower in the stack stay mounted but hidden: they have no boxes.
      if (!element.getClientRects().length) continue;
      const rect = element.getBoundingClientRect();
      if (!shown(element, rect)) continue;
      const { top, left, width, height } = rect;
      found.push({ hint, element, box: { top, left, width, height } });
      break;
    }
  }
  const rank = (item: Found) => [item.hint === 'today-help' ? 1 : 0, item.box.top];
  found.sort((x, y) => rank(x)[0] - rank(y)[0] || rank(x)[1] - rank(y)[1]);
  return found[0] ?? null;
}

const same = (a: Found | null, b: Found | null) =>
  a?.element === b?.element &&
  a?.box.top === b?.box.top &&
  a?.box.left === b?.box.left &&
  a?.box.height === b?.box.height;

/** The card goes under its target, or over it where there is no room below. */
function place(box: Box, card: number): number {
  const least = topInset() + EDGE;
  const below = box.top + box.height + GAP;
  if (below + card <= window.innerHeight - EDGE) return below;
  return Math.max(least, box.top - GAP - card);
}

/** While a hint is open the page stands still: no scrolling and no swiping. Only the
 * card and the thing it explains can be pressed, since some hints say "press here". */
function useStill(target: Element | null) {
  useEffect(() => {
    if (!target) return;
    // The card itself may be long enough to scroll.
    const stop = (event: Event) => {
      if (!(event.target as Element | null)?.closest?.('.coach')) event.preventDefault();
    };
    const allowed = (event: Event) => {
      const node = event.target as Node | null;
      return !!node && (target.contains(node) || !!(node as Element).closest?.('.coach'));
    };
    const block = (event: Event) => {
      if (allowed(event)) return;
      event.preventDefault();
      event.stopPropagation();
    };
    const pressEvents = ['touchstart', 'pointerdown', 'mousedown', 'click'];
    for (const name of pressEvents)
      document.addEventListener(name, block, { capture: true, passive: false });
    const keys = (event: KeyboardEvent) => {
      if (['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', ' '].includes(event.key)) {
        if (!(event.target as Element | null)?.closest('.coach')) event.preventDefault();
      }
    };
    document.addEventListener('wheel', stop, { passive: false });
    document.addEventListener('touchmove', stop, { passive: false });
    document.addEventListener('keydown', keys);
    return () => {
      for (const name of pressEvents) document.removeEventListener(name, block, { capture: true });
      document.removeEventListener('wheel', stop);
      document.removeEventListener('touchmove', stop);
      document.removeEventListener('keydown', keys);
    };
  }, [target]);
}

export function Coach({ seen, onSeen }: { seen: string[]; onSeen: (hints: string[]) => void }) {
  const [found, setFound] = useState<Found | null>(null);
  const previous = useRef<Found | null>(null);
  const since = useRef(0);
  const card = useRef<HTMLDivElement>(null);
  const [top, setTop] = useState<number>();

  useEffect(() => {
    const look = () => {
      const next = find(seen);
      if (!next) {
        previous.current = null;
        setFound(null);
        return;
      }
      // Whole in view and standing still for a moment: the person has stopped at it.
      if (!same(previous.current, next)) since.current = Date.now();
      previous.current = next;
      if (Date.now() - since.current >= SETTLE_MS) {
        setFound((current) => (same(current, next) ? current : next));
      }
    };
    look();
    const timer = setInterval(look, LOOK_MS);
    return () => clearInterval(timer);
  }, [seen]);

  const open = found !== null && !seen.includes(found.hint);
  const element = open ? found.element : null;
  const hint = found?.hint;
  useStill(element);

  // Doing what the hint says is as good as reading it.
  useEffect(() => {
    if (!element || !hint) return;
    const used = (event: Event) => {
      if (element.contains(event.target as Node)) onSeen([hint]);
    };
    document.addEventListener('click', used, true);
    return () => document.removeEventListener('click', used, true);
  }, [element, hint, onSeen]);

  useLayoutEffect(() => {
    if (found) setTop(place(found.box, card.current?.offsetHeight ?? 0));
  }, [found]);

  if (!found || !open) return null;

  const { box } = found;
  return (
    <>
      <div
        key={`ring-${found.hint}`}
        className="coach-ring"
        style={{
          position: 'fixed',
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
        aria-modal="true"
        aria-label={t('coach.title')}
        style={{
          position: 'fixed',
          top,
          visibility: top === undefined ? 'hidden' : undefined,
        }}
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
