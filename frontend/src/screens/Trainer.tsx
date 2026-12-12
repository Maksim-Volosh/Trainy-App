import { useEffect, useState, type ReactNode } from 'react';

import { prefersReducedMotion } from './scene';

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
