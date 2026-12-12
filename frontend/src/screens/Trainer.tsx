import { useEffect, useState, type ReactNode } from 'react';

import { prefersReducedMotion } from './scene';

/** The trainer: a plate seen from the front, turning while it thinks. */
export function PlateRing({ size = 48, spin = false }: { size?: number; spin?: boolean }) {
  return (
    <svg
      className={spin ? 'plate spin' : 'plate'}
      width={size}
      height={size}
      viewBox="0 0 100 100"
      aria-hidden="true"
    >
      <circle className="plate-track" cx="50" cy="50" r="42" />
      <circle className="plate-arc" cx="50" cy="50" r="42" pathLength="100" />
      <circle className="plate-hub" cx="50" cy="50" r="15" />
      <circle className="plate-core" cx="50" cy="50" r="4.5" />
    </svg>
  );
}

/** A line of the trainer: three dots for a moment, then the words. */
export function TrainerSays({ children, typing = 650 }: { children: ReactNode; typing?: number }) {
  const [thinking, setThinking] = useState(() => !prefersReducedMotion());
  useEffect(() => {
    if (!thinking) return;
    const done = setTimeout(() => setThinking(false), typing);
    return () => clearTimeout(done);
  }, [thinking, typing]);
  return (
    <div className="trainer-line">
      <PlateRing size={44} spin={thinking} />
      {thinking ? (
        <div className="bubble typing" aria-hidden="true">
          <i />
          <i />
          <i />
        </div>
      ) : (
        <div className="bubble">{children}</div>
      )}
    </div>
  );
}

/** What the trainer says about the answer just given. */
export function TrainerReply({ children }: { children: ReactNode }) {
  return (
    <div className="trainer-line reply">
      <div className="bubble">{children}</div>
    </div>
  );
}
