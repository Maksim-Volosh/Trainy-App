/** What was left out of a made program because of the places to watch, and why. */
import { type Adjustment } from '../api/client';
import { t } from '../i18n';
import { areaName } from './Pain';

export function Adjustments({ adjustments }: { adjustments: Adjustment[] }) {
  if (adjustments.length === 0) return null;
  return (
    <details className="adjustments">
      <summary>{t('adjust.title', { count: `${adjustments.length}` })}</summary>
      <ul>
        {adjustments.map((item) => {
          const reason = t(
            item.excluded
              ? item.added
                ? 'adjust.excluded'
                : 'adjust.excludedNone'
              : item.added
                ? 'adjust.spared'
                : 'adjust.sparedNone',
            { area: areaName(item.area).toLowerCase() },
          );
          return (
            <li key={`${item.day}-${item.removed}`}>
              <span>
                {item.added
                  ? t('adjust.swap', { removed: item.removed, added: item.added })
                  : t('adjust.removed', { removed: item.removed })}
              </span>
              <small>
                {item.day}: {reason}
              </small>
            </li>
          );
        })}
      </ul>
    </details>
  );
}
