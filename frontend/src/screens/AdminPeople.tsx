import { useCallback } from 'react';

import { getAdminPeople, getAdminPerson } from '../api/client';
import type { AdminPerson } from '../api/client';
import { LoadError, Skeleton } from '../components';
import { formatDate, formatNumber, formatTime } from '../format';
import { useLoad } from '../useLoad';
import { Block, Columns, minutes, Stat, StatGrid } from './AdminParts';

const RISK: Record<string, string> = {
  quit: 'бросил после 1–2 тренировок',
  gone: 'давно не заходил',
  falling: 'почти не выполняет план',
};

const day = (moment: string) => formatDate(moment.slice(0, 10));

const seen = (person: AdminPerson) =>
  person.last_seen_at
    ? `${day(person.last_seen_at)}, ${formatTime(person.last_seen_at)}`
    : 'не заходил';

export function AdminPeople({
  withoutMe,
  onOpen,
}: {
  withoutMe: boolean;
  onOpen: (id: number) => void;
}) {
  const load = useCallback(() => getAdminPeople(withoutMe), [withoutMe]);
  const { data, error, reload } = useLoad(load);
  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  return (
    <>
      {data.length === 0 && <p className="hint">Пока никого.</p>}
      {data.map((person) => (
        <button
          key={person.id}
          type="button"
          className="card admin-person"
          onClick={() => onOpen(person.id)}
        >
          <span className="admin-person-head">
            <b>{person.first_name}</b>
            <small className="hint">{seen(person)}</small>
          </span>
          <small className="hint">
            {person.workouts} трен., {person.sets} подх.
            {person.program_name ? `, «${person.program_name}»` : ', без программы'}
            {person.adherence != null ? `, план ${person.adherence}%` : ''}
          </small>
          {person.risk && <small className="admin-risk">{RISK[person.risk]}</small>}
        </button>
      ))}
    </>
  );
}

/** One person's totals; no single workout or set is shown. */
export function PersonScreen({ id }: { id: number }) {
  const load = useCallback(() => getAdminPerson(id), [id]);
  const { data, error, reload } = useLoad(load);
  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  const { person } = data;
  return (
    <div className="stack">
      <h1>{person.first_name}</h1>
      <p className="hint">
        Пришёл {day(person.joined_at)}, заходил: {seen(person)}. Знакомство{' '}
        {person.onboarded ? 'пройдено' : 'не пройдено'}.
      </p>
      {person.risk && <p className="admin-risk">{RISK[person.risk]}</p>}
      <StatGrid>
        <Stat
          value={person.workouts}
          caption="Тренировок"
          note={
            person.last_workout_on ? `последняя ${formatDate(person.last_workout_on)}` : undefined
          }
        />
        <Stat value={person.sets} caption="Подходов" />
        <Stat
          value={person.adherence == null ? '—' : `${person.adherence}%`}
          caption="Держится плана"
          note={person.program_name ?? 'без программы'}
        />
        <Stat
          value={minutes(data.avg_minutes)}
          caption="Средняя тренировка"
          note={
            data.pace ? `×${formatNumber(Math.round(data.pace * 100) / 100)} от расчёта` : undefined
          }
        />
      </StatGrid>
      <Block title="Тренировки по неделям" hint="Последние восемь недель.">
        <Columns
          values={data.weeks.map((w) => w.workouts)}
          labels={data.weeks.map((w) => w.week_start.slice(8, 10))}
        />
      </Block>
      <Block title="Ещё">
        <p className="hint">
          Замен упражнений: {data.replaced}, болей: {data.pains}, обращений: {data.feedback},
          заходов за неделю: {data.events_week}. Напоминания{' '}
          {data.reminder ? 'включены' : 'выключены'}.
        </p>
      </Block>
    </div>
  );
}
