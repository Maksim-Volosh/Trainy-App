import { useCallback } from 'react';

import { getAdminOverview } from '../api/client';
import { LoadError, Skeleton } from '../components';
import { formatDate, formatTime } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';

const day = (moment: string) => formatDate(moment.slice(0, 10));

/** For the owner only: how many people there are, who came lately and what they wrote. */
export function Admin({ version }: { version: number }) {
  const load = useCallback(() => getAdminOverview().then((data) => ({ data, version })), [version]);
  const { data: loaded, error, reload } = useLoad(load);
  const data = loaded?.data;
  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;

  return (
    <div className="stack">
      <h1>{t('admin.title')}</h1>
      <div className="card">
        <h2>{t('admin.users')}</h2>
        <p>
          {t('admin.usersTotal')}: <b>{data.users_total}</b>
        </p>
        <p>
          {t('admin.usersWeek')}: <b>{data.users_week}</b>
        </p>
      </div>
      <div className="card">
        <h2>{t('admin.workouts')}</h2>
        <p>
          {t('admin.workoutsTotal')}: <b>{data.workouts_total}</b>
        </p>
        <p>
          {t('admin.workoutsWeek')}: <b>{data.workouts_week}</b>
        </p>
      </div>
      <h2 className="label">{t('admin.activity')}</h2>
      {data.users.map((user) => (
        <div key={user.telegram_id} className="card">
          <p>
            <b>{user.first_name}</b> <small className="hint">{user.telegram_id}</small>
          </p>
          <small className="hint">
            {t('admin.userLine', { count: `${user.workouts}` })},{' '}
            {user.last_seen_at
              ? `${day(user.last_seen_at)}, ${formatTime(user.last_seen_at)}`
              : t('admin.never')}
          </small>
        </div>
      ))}
      <h2 className="label">{t('admin.feedback')}</h2>
      {data.feedback.length === 0 && <p className="hint">{t('admin.noFeedback')}</p>}
      {data.feedback.map((item) => (
        <div key={item.id} className="card">
          <small className="hint">
            {t(`feedback.${item.kind}`)}, {item.user_name}, {day(item.created_at)},{' '}
            {t('admin.version', { version: item.app_version })}
          </small>
          <p>{item.text}</p>
        </div>
      ))}
    </div>
  );
}
