import { useState, type KeyboardEvent, type MouseEvent } from 'react';
import { createPortal } from 'react-dom';

import type { RecordInfo } from './api/client';
import { Cup, Sheet } from './components';
import { formatDate, formatWeight, weightText } from './format';
import { t } from './i18n';
import { ShareButton } from './ShareButton';

const TITLE = { gold: 'record.gold', blue: 'record.blue', form: 'record.form' } as const;

interface Result {
  weight: number;
  reps: number;
}

/** What the mark means, and why this very set got it, in numbers of this set. */
function Why({ record, set }: { record: RecordInfo; set: Result }) {
  const lines: string[] = [];
  const weight = formatWeight(set.weight);
  if (record.color === 'gold') {
    for (const kind of record.kinds) {
      if (kind === 'weight' && record.before_weight != null) {
        lines.push(
          t('recordInfo.gold.weight', { weight, before: formatWeight(record.before_weight) }),
        );
      } else if (kind === 'reps' && record.before_reps != null) {
        lines.push(
          t('recordInfo.gold.reps', {
            weight,
            reps: `${set.reps}`,
            before: `${record.before_reps}`,
          }),
        );
      } else if (kind === 'estimate' && record.before_estimate != null) {
        lines.push(
          t('recordInfo.gold.estimate', {
            now: weightText(Math.round(set.weight * (1 + set.reps / 30) * 10) / 10),
            before: weightText(record.before_estimate),
          }),
        );
      }
    }
    if (record.form_returned) lines.push(t('recordInfo.formToo'));
  } else if (record.color === 'blue') {
    lines.push(t('recordInfo.blue', { result: `${weight} × ${set.reps}` }));
  } else {
    const best =
      record.best_weight != null && record.best_reps != null
        ? `${formatWeight(record.best_weight)} × ${record.best_reps}`
        : `${weight} × ${set.reps}`;
    lines.push(t('recordInfo.form', { result: best }));
  }
  // The break only explains the blue cup and the check mark, not an ordinary record.
  if (
    record.color !== 'gold' &&
    record.break_days != null &&
    record.last_before &&
    record.returned_on
  ) {
    lines.push(
      t('recordInfo.break', {
        days: `${record.break_days}`,
        from: formatDate(record.last_before),
        to: formatDate(record.returned_on),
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
export function RecordMark({
  record,
  set,
  share,
}: {
  record: RecordInfo;
  set: Result;
  /** Where the set belongs: with it the sheet offers to share the record to a story. */
  share?: { exercise: string; day: string };
}) {
  const [open, setOpen] = useState(false);
  const title = t(TITLE[record.color]);
  // It may sit inside a button of a set: a tap must not open the set as well.
  const stop = (event: MouseEvent | KeyboardEvent) => event.stopPropagation();
  return (
    <span className="record-wrap" onClick={stop} onKeyDown={stop}>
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
            <Why record={record} set={set} />
            {share && (
              <ShareButton
                card={{ kind: 'record', ...share, weight: set.weight, reps: set.reps }}
              />
            )}
          </Sheet>,
          document.body,
        )}
    </span>
  );
}
