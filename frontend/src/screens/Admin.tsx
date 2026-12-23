import { useCallback, useState } from 'react';

import {
  getAdminOverview,
  getAdminStats,
  getCoachSettings,
  setTrialEvenTargets,
} from '../api/client';
import { Chips, LoadError, Skeleton } from '../components';
import { useBackButton } from '../useBackButton';
import { useLoad } from '../useLoad';
import { AdminPeople, PersonScreen } from './AdminPeople';
import { Feedbacks, Funnel, Health, Overview, Quality, Survey, Time } from './AdminSections';

// The owner reads this, in Russian: the texts are not translated.
const SECTIONS = ['overview', 'people', 'funnel', 'time', 'quality', 'survey', 'system'] as const;
type Section = (typeof SECTIONS)[number];

const NAMES: Record<Section, string> = {
  overview: 'Обзор',
  people: 'Люди',
  funnel: 'Воронка',
  time: 'Время',
  quality: 'Подсказки',
  survey: 'Опрос',
  system: 'Система',
};

const PERIODS = [7, 30, 90] as const;

/** For the owner only: how people use the app, who is at risk, how long workouts take. */
export function Admin({ version }: { version: number }) {
  const [section, setSection] = useState<Section>('overview');
  const [days, setDays] = useState<number>(30);
  // The owner's own accounts are left out until asked: they would blur the numbers.
  const [withoutMe, setWithoutMe] = useState(true);
  const [person, setPerson] = useState<number | null>(null);
  useBackButton(person === null ? null : () => setPerson(null));

  const load = useCallback(
    () =>
      Promise.all([getAdminStats(days, withoutMe), getAdminOverview()]).then(
        ([stats, overview]) => ({ stats, overview, version }),
      ),
    [days, withoutMe, version],
  );
  const { data, error, reload } = useLoad(load);

  if (person !== null) return <PersonScreen id={person} />;
  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  const { stats, overview } = data;

  return (
    <div className="stack">
      <h1>Админка</h1>
      <EvenTargetsSwitch />
      <Chips
        name="section"
        values={SECTIONS}
        selected={section}
        onSelect={setSection}
        label={(value) => NAMES[value]}
      />
      <div className="row admin-filters">
        <Chips
          name="period"
          values={PERIODS}
          selected={PERIODS.find((p) => p === days) ?? 30}
          onSelect={setDays}
          label={(value) => `${value} дн.`}
        />
        <label className="check">
          <input
            type="checkbox"
            checked={withoutMe}
            onChange={(event) => setWithoutMe(event.target.checked)}
          />
          <span>
            <b>без меня</b>
          </span>
        </label>
      </div>
      {section === 'overview' && <Overview stats={stats} />}
      {section === 'people' && <AdminPeople withoutMe={withoutMe} onOpen={setPerson} />}
      {section === 'funnel' && <Funnel stats={stats} />}
      {section === 'time' && <Time stats={stats} />}
      {section === 'quality' && <Quality stats={stats} />}
      {section === 'survey' && <Survey withoutMe={withoutMe} />}
      {section === 'system' && <Health stats={stats} />}
      {section === 'system' && <Feedbacks overview={overview} />}
    </div>
  );
}

/** Turns even targets on for the admin's own account only. */
function EvenTargetsSwitch() {
  const load = useCallback(() => getCoachSettings(), []);
  const { data } = useLoad(load);
  const [chosen, setChosen] = useState<boolean>();
  const [failed, setFailed] = useState(false);

  if (!data) return null;
  const on = chosen ?? data.even_targets === true;
  const change = (next: boolean) => {
    setChosen(next);
    setFailed(false);
    setTrialEvenTargets(next).catch(() => {
      setChosen(!next);
      setFailed(true);
    });
  };

  return (
    <>
      <label className="check">
        <input type="checkbox" checked={on} onChange={(event) => change(event.target.checked)} />
        <span>
          <b>Понимающий рост (тест)</b>
          <small>Ровные подходы вместо «все по 12». Только у тебя.</small>
        </span>
      </label>
      {failed && <p className="error">Не сохранилось, попробуй ещё раз.</p>}
    </>
  );
}
