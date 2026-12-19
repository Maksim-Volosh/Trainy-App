/** What was left out of a made program because of the places to watch, and why. */
import { type Adjustment } from '../api/client';
import { t } from '../i18n';
import { areaName } from './Pain';

const quoted = (names: string[]) => names.map((name) => `«${name}»`).join(', ');
const unique = (names: string[]) => [...new Set(names)];

/** One place to watch: what was replaced by what, and the reason said once. */
type Group = {
  area: NonNullable<Adjustment['area']>;
  excluded: boolean;
  swaps: Map<string, string[]>;
  dropped: string[];
};

/** The same place and the same choice make one group, whatever the day. */
function grouped(items: Adjustment[]): Group[] {
  const groups = new Map<string, Group>();
  for (const item of items) {
    const area = item.area ?? 'other';
    const key = `${area}-${item.excluded}`;
    const fresh: Group = { area, excluded: item.excluded, swaps: new Map(), dropped: [] };
    const group = groups.get(key) ?? fresh;
    if (item.added)
      group.swaps.set(item.added, [...(group.swaps.get(item.added) ?? []), item.removed]);
    else group.dropped.push(item.removed);
    groups.set(key, group);
  }
  return [...groups.values()];
}

export function Adjustments({ adjustments }: { adjustments: Adjustment[] }) {
  if (adjustments.length === 0) return null;
  const byArea = adjustments.filter((item) => item.reason === 'area');
  const other = adjustments.filter((item) => item.reason !== 'area');
  return (
    <details className="adjustments">
      <summary>
        {t(other.length === 0 ? 'adjust.title' : 'adjust.titleAll', {
          count: `${adjustments.length}`,
        })}
      </summary>
      <ul>
        {grouped(byArea).map((group) => {
          const reasons = [
            group.swaps.size > 0 && t(group.excluded ? 'adjust.why.excluded' : 'adjust.why.spared'),
            group.dropped.length > 0 &&
              t(group.excluded ? 'adjust.why.excludedNone' : 'adjust.why.sparedNone'),
          ].filter(Boolean);
          return (
            <li key={`${group.area}-${group.excluded}`}>
              <strong>
                {t(group.excluded ? 'adjust.group.excluded' : 'adjust.group.spared', {
                  area: areaName(group.area),
                })}
              </strong>
              {[...group.swaps].map(([added, removed]) => (
                <span key={added}>
                  {t('adjust.swap', { removed: quoted(unique(removed)), added })}
                </span>
              ))}
              {group.dropped.length > 0 && (
                <span>{t('adjust.removed', { removed: quoted(unique(group.dropped)) })}</span>
              )}
              <small>{reasons.join('. ')}</small>
            </li>
          );
        })}
        {other.map((item) => {
          const text =
            item.reason === 'added'
              ? t('adjust.added', {
                  muscle: t(`muscle.${item.muscle ?? 'chest'}`),
                  added: item.added ?? '',
                })
              : t('adjust.time', { removed: item.removed });
          return (
            <li key={`${item.day}-${item.reason}-${item.added ?? item.removed}`}>
              <span>{text}</span>
              <small>{item.day}</small>
            </li>
          );
        })}
      </ul>
    </details>
  );
}
