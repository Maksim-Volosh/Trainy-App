import { useState, type KeyboardEvent, type MouseEvent } from 'react';
import { createPortal } from 'react-dom';

import type { RecordInfo } from './api/client';
import { Cup, Sheet } from './components';
import { formatDate, formatWeight } from './format';
import { t } from './i18n';

const KIND_TEXT = {
  weight: 'recordInfo.gold.weight',
  reps: 'recordInfo.gold.reps',
  estimate: 'recordInfo.gold.estimate',
} as const;

const TITLE = { gold: 'record.gold', blue: 'record.blue', form: 'record.form' } as const;

/** What the mark means, and why this very set got it. */
function Why({ record }: { record: RecordInfo }) {
  const lines: string[] = [];
  if (record.color === 'gold') {
    for (const kind of record.kinds) lines.push(t(KIND_TEXT[kind]));
  } else {
    lines.push(t(record.color === 'blue' ? 'recordInfo.blue' : 'recordInfo.form'));
  }
  if (record.break_days != null) {
    lines.push(
      t('recordInfo.break', {
        days: `${record.break_days}`,
        date: record.break_from ? formatDate(record.break_from) : '',
      }),
    );
  }
  if (record.color === 'form' && record.best_weight != null && record.best_reps != null) {
    lines.push(
      t('recordInfo.matched', {
        result: `${formatWeight(record.best_weight)} × ${record.best_reps}`,
      }),
    );
  }
  return (
    <>
      {lines.map((line) => (
        <p key={line}>{line}</p>
      ))}
    </>
  );
}

/** A cup or a check mark that explains itself when tapped. */
export function RecordMark({ record }: { record: RecordInfo }) {
  const [open, setOpen] = useState(false);
  const title = t(TITLE[record.color]);
  // It may sit inside a button of a set: a tap must not open the set as well.
  const stop = (event: MouseEvent | KeyboardEvent) => event.stopPropagation();
  return (
    <span onClick={stop} onKeyDown={stop}>
      <span
        role="button"
        tabIndex={0}
        className="record-mark"
        aria-label={title}
        onClick={() => setOpen(true)}
        onKeyDown={(event) => event.key === 'Enter' && setOpen(true)}
      >
        <Cup color={record.color} />
      </span>
      {/* Out of the row: inside a button that opens a workout, a tap would leave the screen. */}
      {open &&
        createPortal(
          <Sheet title={title} onClose={() => setOpen(false)}>
            <Why record={record} />
          </Sheet>,
          document.body,
        )}
    </span>
  );
}
