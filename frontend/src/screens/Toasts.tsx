import { useEffect, useRef, useState } from 'react';

import { t } from '../i18n';
import { subscribe, type Notice } from '../notify';
import { Icon } from '../icons';

const SHOWN_MS = 2200;
const LEAVING_MS = 260;

/** The latest notice, sliding in over the screen and fading out by itself. */
export function Toasts() {
  const [current, setCurrent] = useState<{ id: number; notice: Notice } | null>(null);
  const [leaving, setLeaving] = useState(false);
  const counter = useRef(0);

  useEffect(
    () =>
      subscribe((notice) => {
        counter.current += 1;
        setLeaving(false);
        setCurrent({ id: counter.current, notice });
      }),
    [],
  );

  useEffect(() => {
    if (!current) return;
    const leave = setTimeout(() => setLeaving(true), SHOWN_MS);
    const gone = setTimeout(() => setCurrent(null), SHOWN_MS + LEAVING_MS);
    return () => {
      clearTimeout(leave);
      clearTimeout(gone);
    };
  }, [current]);

  if (!current) return null;
  return (
    <div
      key={current.id}
      className={`toast ${current.notice === 'saved' ? 'good' : 'plain'}${leaving ? ' leaving' : ''}`}
      role="status"
    >
      <Icon name="check" /> {t(`toast.${current.notice}`)}
    </div>
  );
}
