import { useCallback } from 'react';

import { getProgressChanges, type ProgressChange } from '../api/client';
import { t } from '../i18n';
import { Icon } from '../icons';
import { useLoad } from '../useLoad';

type Status = ProgressChange['after'];
// From the worst to the best, the same order as in the message of the bot.
const ORDER: Status[] = ['decline', 'plateau', 'holding', 'slow', 'growing'];
const WAY_ICONS = { better: 'up', worse: 'down', unclear: 'search', steady: 'minus' } as const;

/** Whether a change is for the better; with little data on either side there is no telling. */
function wayOf(before: Status, after: Status): keyof typeof WAY_ICONS {
  if (before === 'low_data' || after === 'low_data') return 'unclear';
  return ORDER.indexOf(after) > ORDER.indexOf(before) ? 'better' : 'worse';
}

/** Which exercises changed their progress because of this workout, and which way. */
export function ProgressChanges({ id }: { id: number }) {
  // A failed read only means no list of changes.
  const { data: changes } = useLoad(useCallback(() => getProgressChanges(id), [id]));
  if (!Array.isArray(changes) || changes.length === 0) return null;
  return (
    <div className="card done-progress">
      <h2>{t('summary.progress')}</h2>
      <ul>
        {changes.map((change) => {
          // Worse by the best set only: the repetitions went up or held.
          const way = change.steady ? 'steady' : wayOf(change.before, change.after);
          return (
            <li key={change.exercise_id} className="progress-line">
              <span className={`way ${way}`} role="img" aria-label={t(`summary.way.${way}`)}>
                <Icon name={WAY_ICONS[way]} />
              </span>
              <span>
                <strong>{change.name}</strong>
                <span className="progress-change">
                  {change.before === 'low_data' ? (
                    <small>{t('summary.progressNew')}</small>
                  ) : (
                    <>
                      <span className={`status ${change.before}`}>
                        {t(`status.${change.before}`)}
                      </span>
                      {' → '}
                    </>
                  )}
                  <span className={`status ${change.after}`}>{t(`status.${change.after}`)}</span>
                </span>
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
