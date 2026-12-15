/** Everything about "how is it going": exercises, the sets of the week, the calendar. */
import { useCallback, useState } from 'react';

import {
  getMuscleProgress,
  getProgress,
  getToday,
  type MuscleProgress,
  type ProgressOverview,
  type Today,
} from '../api/client';
import { Cell, LoadError, Skeleton } from '../components';
import { formatDate, today } from '../format';
import { t } from '../i18n';
import { useLoad } from '../useLoad';
import { CalendarScreen } from './CalendarScreen';
import { MuscleWeek } from './MuscleWeek';
import { ProgressScreen } from './ProgressScreen';

const SECTIONS = [
  ['exercises', 'progress.segExercises'],
  ['week', 'progress.segWeek'],
  ['calendar', 'progress.segCalendar'],
] as const;
export type ProgressSection = (typeof SECTIONS)[number][0];

function Week({ version, onTargets }: { version: number; onTargets: () => void }) {
  const load = useCallback(() => {
    void version;
    return Promise.all([
      getToday(today(), null, null, null),
      getProgress(today()),
      getMuscleProgress(today()),
    ]);
  }, [version]);
  const { data, error, reload } = useLoad<[Today, ProgressOverview, MuscleProgress]>(load);

  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  const [{ muscles }, { weeks }, trends] = data;

  return (
    <>
      {muscles ? (
        <MuscleWeek progress={trends} volume={muscles} />
      ) : (
        <p className="hint">{t('progress.noCounter')}</p>
      )}
      {muscles && (
        <ul className="group">
          <li>
            <Cell title={t('progress.targets')} onClick={onTargets} />
          </li>
        </ul>
      )}
      <section className="card">
        <h2>{t('progress.weeks')}</h2>
        <ul className="list">
          {weeks.map((week, index) => (
            <li key={week.start} className="week-row">
              <span>
                {index === weeks.length - 1
                  ? t('progress.thisWeek')
                  : t('progress.week', { date: formatDate(week.start) })}
              </span>
              <strong>{week.workouts}</strong>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}

interface Props {
  version: number;
  initial?: ProgressSection;
  onOpenExercise: (id: number) => void;
  onOpenWorkout: (id: number) => void;
  onTargets: () => void;
}

export function ProgressTab(props: Props) {
  const { version } = props;
  const [section, setSection] = useState<ProgressSection>(props.initial ?? 'exercises');
  const at = SECTIONS.findIndex(([name]) => name === section);

  return (
    <>
      <h1>{t('progress.title')}</h1>
      <div className="seg" role="group" aria-label={t('progress.title')}>
        <i aria-hidden="true" style={{ transform: `translateX(${at * 100}%)` }} />
        {SECTIONS.map(([name, label]) => (
          <button
            key={name}
            type="button"
            aria-pressed={section === name}
            onClick={() => setSection(name)}
          >
            {t(label)}
          </button>
        ))}
      </div>
      <div key={section} className="seg-body">
        {section === 'exercises' && (
          <ProgressScreen version={version} onOpen={props.onOpenExercise} />
        )}
        {section === 'week' && <Week version={version} onTargets={props.onTargets} />}
        {section === 'calendar' && (
          <CalendarScreen version={version} onOpen={props.onOpenWorkout} />
        )}
      </div>
    </>
  );
}
