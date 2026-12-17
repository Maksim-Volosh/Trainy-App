/** First run hints: one at a time, on the thing they are about, with the rest dimmed.
 * Elements opt in with data-coach="<id>"; the order here decides which comes first. */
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

/** How often the screen is looked at; a hint appears once its target stands still. */
const LOOK_MS = 120;
const GAP = 14;
/** Space kept free at the edges of the screen when the hint is scrolled into view. */
const EDGE = 16;

/** A box in page coordinates: it moves with the page, so scrolling needs no redraw. */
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
  /** The target sticks to the screen (a floating button): its box is in screen coordinates and
   * the page is never scrolled for it. */
  pinned: boolean;
  /** The panel the target scrolls in (a sheet), if it is not the page itself. The page cannot
   * bring such a target into view: this one is scrolled instead. */
  scroller: HTMLElement | null;
}

/** The nearest ancestor that scrolls by itself, not counting the page. */
function scrollerOf(element: Element): HTMLElement | null {
  for (
    let node = element.parentElement;
    node && node !== document.body;
    node = node.parentElement
  ) {
    const { overflowY } = getComputedStyle(node);
    if (
      (overflowY === 'auto' || overflowY === 'scroll') &&
      node.scrollHeight > node.clientHeight + 1
    )
      return node;
  }
  return null;
}

/** The first unseen hint whose element is on screen. */
function find(seen: readonly string[]): Found | null {
  // An open panel covers the page: only what is on the panel can be explained.
  const root: ParentNode = document.querySelector('.backdrop') ?? document;
  // While a screen is still loading, whatever is already there (the help button) is not the
  // first step of the story: nothing is shown until the content has come.
  for (const loading of root.querySelectorAll('[aria-busy="true"]')) {
    if (loading.getClientRects().length) return null;
  }
  for (const hint of HINTS) {
    if (seen.includes(hint)) continue;
    for (const element of root.querySelectorAll(`[data-coach="${hint}"]`)) {
      // Screens lower in the stack stay mounted but hidden: they have no boxes.
      if (!element.getClientRects().length) continue;
      const { top, left, width, height } = element.getBoundingClientRect();
      const position = getComputedStyle(element).position;
      const scroller = scrollerOf(element);
      // In a scrolling panel the target is placed by screen coordinates, like a floating one.
      const pinned = position === 'fixed' || position === 'sticky' || scroller !== null;
      const offset = pinned
        ? { top, left }
        : { top: top + window.scrollY, left: left + window.scrollX };
      return { hint, element, pinned, scroller, box: { ...offset, width, height } };
    }
  }
  return null;
}

const same = (a: Found | null, b: Found | null) =>
  a?.element === b?.element && a?.box.top === b?.box.top && a?.box.height === b?.box.height;

/** Telegram's own buttons cover the top of the page in full screen. */
function topInset(): number {
  const style = getComputedStyle(document.documentElement);
  const value = (name: string) => parseFloat(style.getPropertyValue(name)) || 0;
  return value('--tg-safe-area-inset-top') + value('--tg-content-safe-area-inset-top');
}

/** Where the card goes (page coordinates) and where the page should scroll to show both. */
function place(box: Box, card: number, pinned: boolean): { top: number; scroll: number } {
  if (pinned) {
    // Screen coordinates, over the target, the page stands where it is.
    const least = topInset() + EDGE;
    return { top: Math.max(least, box.top - GAP - card), scroll: window.scrollY };
  }
  const screen = window.innerHeight;
  const room = screen - topInset() - 2 * EDGE;
  const below = box.top + box.height + GAP;
  const above = box.top - GAP - card;
  let top: number;
  let from: number;
  let to: number;
  if (box.height + GAP + card <= room) {
    // Under the target if the screen allows, otherwise over it.
    const under = below + card <= window.scrollY + screen - EDGE || above < window.scrollY;
    top = under ? below : above;
    from = Math.min(box.top, top);
    to = Math.max(box.top + box.height, top + card);
  } else {
    // A tall target: its top at the top of the screen, the card over its bottom.
    from = box.top;
    to = box.top + room;
    top = to - card;
  }
  const visible = window.scrollY + topInset() + EDGE;
  const fits = from >= visible && to <= window.scrollY + screen - EDGE;
  const centred = from - topInset() - EDGE - Math.max(0, (room - (to - from)) / 2);
  const most = document.documentElement.scrollHeight - screen;
  return { top, scroll: fits ? window.scrollY : Math.min(Math.max(0, centred), most) };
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

  // The card goes under its target or over it; the page scrolls once, smoothly, to show both.
  useLayoutEffect(() => {
    if (!found) return;
    const { top: cardTop, scroll } = place(
      found.box,
      card.current?.offsetHeight ?? 0,
      found.pinned,
    );
    setTop(cardTop);
    if (found.scroller) {
      // The panel is scrolled, not the page: the target ends up under the card, in view.
      const wanted = topInset() + EDGE + (card.current?.offsetHeight ?? 0) + GAP;
      const delta = found.box.top - wanted;
      if (Math.abs(delta) > 1) {
        found.scroller.scrollTo({ top: found.scroller.scrollTop + delta, behavior: 'smooth' });
      }
      return;
    }
    if (Math.abs(scroll - window.scrollY) > 1) {
      // A long way is crossed at once: seconds of scrolling past the whole page tire the eyes.
      const near = Math.abs(scroll - window.scrollY) <= window.innerHeight;
      window.scrollTo({ top: scroll, behavior: near ? 'smooth' : 'instant' });
    }
  }, [found]);

  if (!found || !open) return null;

  const { box } = found;
  return (
    <>
      <div
        key={`ring-${found.hint}`}
        className="coach-ring"
        style={{
          position: found.pinned ? 'fixed' : undefined,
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
          position: found.pinned ? 'fixed' : undefined,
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
