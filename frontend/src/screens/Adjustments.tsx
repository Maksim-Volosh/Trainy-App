/** What was left out of a made program because of the places to watch, and why. */
import { type Adjustment } from '../api/client';
import { t } from '../i18n';
import { areaName } from './Pain';

export function Adjustments({ adjustments }: { adjustments: Adjustment[] }) {
  if (adjustments.length === 0) return null;
  return (
    <details className="adjustments">
      <summary>
        {t(
          adjustments.every((item) => item.reason === 'area') ? 'adjust.title' : 'adjust.titleAll',
          {
            count: `${adjustments.length}`,
          },
        )}
      </summary>
      <ul>
        {adjustments.map((item) => {
          if (item.reason === 'added' || item.reason === 'time') {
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
          }
          const reason = t(
            item.excluded
              ? item.added
                ? 'adjust.excluded'
                : 'adjust.excludedNone'
              : item.added
                ? 'adjust.spared'
                : 'adjust.sparedNone',
            { area: areaName(item.area ?? 'other').toLowerCase() },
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
