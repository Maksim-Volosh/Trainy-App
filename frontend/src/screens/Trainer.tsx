import { useEffect, useState, type ReactNode } from 'react';

import { Icon } from '../icons';
import { prefersReducedMotion } from './scene';

/** The trainer's mark: a dumbbell on a glowing tile, pulsing while it thinks. */
export function TrainerMark({ size = 48, spin = false }: { size?: number; spin?: boolean }) {
  return (
    <span
      className={spin ? 'mark pulse' : 'mark'}
      style={{ width: size, height: size, borderRadius: size * 0.3 }}
      aria-hidden="true"
    >
      <Icon name="dumbbell" />
    </span>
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
      <TrainerMark size={40} spin={thinking} />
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
