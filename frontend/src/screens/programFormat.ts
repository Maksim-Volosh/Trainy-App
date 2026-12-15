import { formatDuration } from '../format';
import { t } from '../i18n';
import type { ItemDraft, TargetDraft } from './programDraft';

/** "3×8–12", with the pyramid named. */
export function formatTarget(target: TargetDraft): string {
  const text = `${target.sets}×${target.reps_low}–${target.reps_high}`;
  return target.scheme === 'pyramid' ? t('program.pyramidShort', { target: text }) : text;
}

export function formatItem(item: ItemDraft, shared: TargetDraft): string {
  const kind = item.record_type ?? 'weighted';
  // Without weight there is a goal only when it was set by hand.
  if (kind !== 'weighted' && !item.custom) return '';
  if (kind === 'time' || kind === 'cardio') return formatDuration(Number(item.reps_low) || 0);
  if (kind === 'reps' || kind === 'flex') return `${formatTarget(item)} · ${t('program.own')}`;
  const text = formatTarget(item.custom ? item : shared);
  return item.custom ? `${text} · ${t('program.own')}` : text;
}
