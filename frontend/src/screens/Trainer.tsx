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

/** Text that is typed out letter by letter; the room for it is kept so the page does not move. */
function Typed({
  text,
  delay = 800,
  speed = 20,
}: {
  text: string;
  delay?: number;
  speed?: number;
}) {
  const [count, setCount] = useState(() => (prefersReducedMotion() ? text.length : 0));
  useEffect(() => {
    if (count >= text.length) return;
    const timer = setTimeout(() => setCount(count + 1), count === 0 ? delay : speed);
    return () => clearTimeout(timer);
  }, [count, text, delay, speed]);
  if (count >= text.length) return <>{text}</>;
  return (
    <>
      <span className="sr-only">{text}</span>
      <span aria-hidden="true">
        {text.slice(0, count)}
        <span className="untyped">{text.slice(count)}</span>
      </span>
    </>
  );
}

/** What the trainer says about the answer just given: typed out after the question. */
export function TrainerReply({ children }: { children: ReactNode }) {
  return (
    <div className="trainer-line reply">
      <div className="bubble">
        {typeof children === 'string' ? <Typed text={children} /> : children}
      </div>
    </div>
  );
}
