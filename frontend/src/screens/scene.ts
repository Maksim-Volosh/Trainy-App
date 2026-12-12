/** Small clocks for the animated scenes of the first run. */

import { useEffect, useState } from 'react';

export function prefersReducedMotion(): boolean {
  return (
    typeof window !== 'undefined' &&
    !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  );
}

/**
 * How many of the given moments (milliseconds from the start) have passed while `active`.
 * With "reduce motion" all of them have passed at once: the scene shows its last frame.
 * Changing `replay` starts it again; a scene that is not on view is put back to the start.
 */
export function useStages(active: boolean, times: readonly number[], replay = 0): number {
  const [stage, setStage] = useState(0);
  useEffect(() => {
    const timers = [setTimeout(() => setStage(0), 0)];
    if (active) {
      times.forEach((ms, index) => timers.push(setTimeout(() => setStage(index + 1), ms)));
    }
    return () => timers.forEach(clearTimeout);
  }, [active, times, replay]);
  return prefersReducedMotion() ? times.length : stage;
}

/** A number that runs up to `target` once `active`. */
export function useCount(target: number, active: boolean, duration = 1200): number {
  const [value, setValue] = useState(0);
  useEffect(() => {
    if (!active) {
      const reset = setTimeout(() => setValue(0), 0);
      return () => clearTimeout(reset);
    }
    const start = performance.now();
    let frame = 0;
    const tick = (now: number) => {
      const done = Math.min(1, (now - start) / duration);
      setValue(Math.round(target * (1 - (1 - done) ** 3)));
      if (done < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [target, active, duration]);
  return prefersReducedMotion() ? target : value;
}
