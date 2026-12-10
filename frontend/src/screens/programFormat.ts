import { t } from '../i18n';
import type { ItemDraft, TargetDraft } from './programDraft';

/** "3×8–12", with the pyramid named. */
export function formatTarget(target: TargetDraft): string {
  const text = `${target.sets}×${target.reps_low}–${target.reps_high}`;
  return target.scheme === 'pyramid' ? t('program.pyramidShort', { target: text }) : text;
}

export function formatItem(item: ItemDraft, shared: TargetDraft): string {
  const text = formatTarget(item.custom ? item : shared);
  return item.custom ? `${text} · ${t('program.own')}` : text;
}
