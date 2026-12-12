/** Moving rows of a list with a finger: hold a row, then drag it. */

import {
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type KeyboardEvent,
  type PointerEvent,
} from 'react';

import { haptic } from '../telegram';

const HOLD_MS = 300;
/** A finger that moves this far before the hold is over is scrolling. */
const SLACK = 8;

interface Drag {
  from: number;
  to: number;
  offset: number;
  height: number;
}

export type RowProps = ReturnType<ReturnType<typeof useDragOrder>>;

export function useDragOrder(onMove: (from: number, to: number) => void) {
  const [drag, setDrag] = useState<Drag>();
  const stop = useRef<() => void>(undefined);
  useEffect(() => () => stop.current?.(), []);

  const start = (event: PointerEvent<HTMLElement>, from: number) => {
    if (event.button > 0) return;
    stop.current?.();
    const row = event.currentTarget;
    const list = [...row.parentElement!.children] as HTMLElement[];
    const { clientX: x, clientY: y } = event;
    let current: Drag | undefined;

    const move = (moved: globalThis.PointerEvent) => {
      if (!current) {
        if (Math.hypot(moved.clientX - x, moved.clientY - y) > SLACK) end();
        return;
      }
      const offset = moved.clientY - y;
      const own = list[from];
      const middle = own.offsetTop + own.offsetHeight / 2 + offset;
      const to = list.filter(
        (other, index) => index !== from && other.offsetTop + other.offsetHeight / 2 < middle,
      ).length;
      current = { ...current, offset, to };
      setDrag(current);
    };
    // Registered before the touch starts moving, or the page would scroll under the row.
    const hold = (touch: TouchEvent) => {
      if (current) touch.preventDefault();
    };
    const swallow = (click: Event) => {
      click.stopPropagation();
      click.preventDefault();
    };
    const end = () => {
      clearTimeout(timer);
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', drop);
      window.removeEventListener('pointercancel', end);
      window.removeEventListener('touchmove', hold);
      setDrag(undefined);
      // The pager must not take the end of this gesture for a swipe.
      setTimeout(() => delete document.body.dataset.dragging);
    };
    const drop = () => {
      const done = current;
      end();
      if (!done) return;
      // Releasing a dragged row is not a tap on it.
      window.addEventListener('click', swallow, { capture: true, once: true });
      setTimeout(() => window.removeEventListener('click', swallow, { capture: true }), 50);
      if (done.to !== done.from) onMove(done.from, done.to);
    };
    const timer = setTimeout(() => {
      const gap = parseFloat(getComputedStyle(row.parentElement!).rowGap) || 0;
      current = { from, to: from, offset: 0, height: row.offsetHeight + gap };
      document.body.dataset.dragging = 'true';
      haptic('tap');
      setDrag(current);
    }, HOLD_MS);

    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', drop);
    window.addEventListener('pointercancel', end);
    window.addEventListener('touchmove', hold, { passive: false });
    stop.current = end;
  };

  /** What a row needs to take part: put it on every child of the list. */
  const rowProps = (index: number) => {
    let style: CSSProperties | undefined;
    if (drag) {
      const { from, to, offset, height } = drag;
      const between = index > from ? index <= to : index < from && index >= to;
      if (index === from) style = { transform: `translateY(${offset}px)` };
      else if (between) {
        style = { transform: `translateY(${index > from ? -height : height}px)` };
      }
    }
    return {
      style,
      className: drag ? (index === drag.from ? 'dragged' : 'making-way') : undefined,
      onPointerDown: (event: PointerEvent<HTMLElement>) => start(event, index),
      onContextMenu: (event: { preventDefault: () => void }) => event.preventDefault(),
      // The same move without a finger: Alt with the arrow up or down.
      onKeyDown: (event: KeyboardEvent<HTMLElement>) => {
        if (!event.altKey || (event.key !== 'ArrowUp' && event.key !== 'ArrowDown')) return;
        const to = index + (event.key === 'ArrowUp' ? -1 : 1);
        const count = event.currentTarget.parentElement?.children.length ?? 0;
        if (to < 0 || to >= count) return;
        event.preventDefault();
        onMove(index, to);
      },
    };
  };

  return rowProps;
}

export function moved<T>(list: T[], from: number, to: number): T[] {
  const next = [...list];
  next.splice(to, 0, ...next.splice(from, 1));
  return next;
}
