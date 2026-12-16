import { useEffect, useState } from 'react';

import { getCoachSettings, getProfile, saveCoachSettings } from '../api/client';
import { Cell } from '../components';
import { t } from '../i18n';
import { Icon } from '../icons';
import { articles } from './articles';
import { openArticle } from './open';

/** After this many read articles the card has done its job. */
const ENOUGH = 3;

/** «Start with the basics» on Today: for a beginner, until closed or three articles are read. */
export function StartCard() {
  const [read, setRead] = useState<string[] | null>(null);
  const [beginner, setBeginner] = useState(false);

  useEffect(() => {
    let alive = true;
    // Any failure only means no card.
    getCoachSettings().then(
      (coach) => alive && setRead(Array.isArray(coach?.lessons_read) ? coach.lessons_read : null),
      () => undefined,
    );
    getProfile().then(
      (profile) => alive && setBeginner(!profile?.experience || profile.experience === 'beginner'),
      () => undefined,
    );
    return () => {
      alive = false;
    };
  }, []);

  const list = articles();
  const next = list.find((a) => !read?.includes(a.id));
  if (!read || !beginner || !next || read.includes('card')) return null;
  if (list.filter((a) => read.includes(a.id)).length >= ENOUGH) return null;

  const close = () => {
    setRead([...read, 'card']);
    getCoachSettings()
      .then((coach) => {
        const current = Array.isArray(coach.lessons_read) ? coach.lessons_read : [];
        if (current.includes('card')) return;
        return saveCoachSettings({ ...coach, lessons_read: [...current, 'card'] });
      })
      .catch(() => undefined);
  };

  return (
    <div className="know-card">
      <ul className="group">
        <li>
          <Cell
            icon="bulb"
            title={t('knowledge.card.title')}
            sub={t('knowledge.card.sub')}
            onClick={() => openArticle(next.id)}
          />
        </li>
      </ul>
      <button type="button" className="icon" aria-label={t('knowledge.card.close')} onClick={close}>
        <Icon name="close" />
      </button>
    </div>
  );
}
