import { useCallback } from 'react';

import { getHistory, type HistoryItem } from '../api/client';
import { Cup, LoadError, Skeleton } from '../components';
import { formatDate } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';

function title(item: HistoryItem): string {
  if (item.day_name) return item.day_name;
  return t(item.source === 'import' ? 'history.import' : 'history.free');
}

export function HistoryScreen(props: { version: number; onOpen: (id: number) => void }) {
  const { version, onOpen } = props;
  const load = useCallback(() => {
    void version;
    return getHistory();
  }, [version]);
  const { data, error, reload } = useLoad(load);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;

  return (
    <>
      <h1>{t('history.title')}</h1>
      {data.length === 0 && <p className="hint">{t('history.empty')}</p>}
      <ul className="list stack">
        {data.map((item) => (
          <li key={item.id}>
            <button type="button" className="card history-row" onClick={() => onOpen(item.id)}>
              <span className="history-head">
                <strong>{formatDate(item.performed_on)}</strong>
                <span className="cups">
                  {item.gold > 0 && (
                    <>
                      <Cup color="gold" /> {item.gold}
                    </>
                  )}
                  {item.blue > 0 && (
                    <>
                      <Cup color="blue" /> {item.blue}
                    </>
                  )}
                </span>
              </span>
              <small>
                {[
                  title(item),
                  ...(item.minutes === null
                    ? []
                    : [t('history.minutes', { count: `${item.minutes}` })]),
                  t('history.sets', { count: `${item.sets}` }),
                ].join(' · ')}
              </small>
              <small>{item.exercises.join(', ')}</small>
            </button>
          </li>
        ))}
      </ul>
    </>
  );
}
