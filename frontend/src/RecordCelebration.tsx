import { useEffect, useRef, useState } from 'react';

import type { RecordInfo } from './api/client';
import { Cup } from './components';
import { formatWeight } from './format';
import { t } from './i18n';
import { haptic } from './telegram';

interface Done {
  id: number;
  weight: number;
  reps: number;
  record?: RecordInfo | null;
}

interface Shown {
  color: 'gold' | 'blue';
  result: string;
  before: string | null;
}

const SHOWN_FOR = 3600;

/** What the set beat, when the record says it in numbers. */
function beforeText(record: RecordInfo, set: Done): string | null {
  if (record.color !== 'gold') return null;
  if (record.kinds.includes('weight') && record.before_weight != null) {
    return formatWeight(record.before_weight);
  }
  if (record.kinds.includes('reps') && record.before_reps != null) {
    return `${formatWeight(set.weight)} × ${record.before_reps}`;
  }
  return null;
}

/**
 * A quiet golden card right after a set that is a record, with a light buzz of the phone.
 * Only sets that appear while the screen is open count: opening a finished workout stays calm.
 */
export function RecordCelebration({ sets, name }: { sets: Done[]; name: string }) {
  const seen = useRef(new Set(sets.map((set) => set.id)));
  const [shown, setShown] = useState<(Shown & { key: number }) | null>(null);

  useEffect(() => {
    const fresh = sets.filter((set) => !seen.current.has(set.id));
    fresh.forEach((set) => seen.current.add(set.id));
    const found = fresh.find((set) => set.record && set.record.color !== 'form');
    if (!found?.record || found.record.color === 'form') return;
    haptic('success');
    setShown({
      key: found.id,
      color: found.record.color,
      result: `${formatWeight(found.weight)} × ${found.reps}`,
      before: beforeText(found.record, found),
    });
  }, [sets]);

  useEffect(() => {
    if (!shown) return;
    const timer = window.setTimeout(() => setShown(null), SHOWN_FOR);
    return () => window.clearTimeout(timer);
  }, [shown]);

  if (!shown) return null;
  return (
    <div key={shown.key} className={`celebrate ${shown.color}`} role="status">
      <Cup color={shown.color} />
      <div>
        <strong>{t(shown.color === 'gold' ? 'celebrate.gold' : 'celebrate.blue')}</strong>
        <span>
          {name}: {shown.result}
        </span>
        {shown.before && <small>{t('celebrate.before', { before: shown.before })}</small>}
      </div>
    </div>
  );
}
