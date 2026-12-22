import { useState, type KeyboardEvent, type MouseEvent } from 'react';
import { createPortal } from 'react-dom';

import { Sheet } from './components';
import { t } from './i18n';
import { Icon } from './icons';

/** A set has a note: only an icon in the row, so a long text never breaks it. A tap opens it. */
export function NoteMark({ note }: { note: string }) {
  const [open, setOpen] = useState(false);
  const title = t('workout.setNote');
  // It may sit inside a button that opens a workout: a tap must not leave the screen.
  const stop = (event: MouseEvent | KeyboardEvent) => event.stopPropagation();
  return (
    <span className="record-wrap" onClick={stop} onKeyDown={stop}>
      <span
        role="button"
        tabIndex={0}
        className="note-mark opens"
        aria-label={title}
        onClick={() => setOpen(true)}
        onKeyDown={(event) => event.key === 'Enter' && setOpen(true)}
      >
        <Icon name="note" />
      </span>
      {open &&
        createPortal(
          <Sheet title={title} onClose={() => setOpen(false)}>
            <p className="note-text">{note}</p>
          </Sheet>,
          document.body,
        )}
    </span>
  );
}
