import { useCallback } from 'react';

import { getAdminAccessRequests, getAdminSurvey } from '../api/client';
import type { AdminOverview, AdminStats } from '../api/client';
import { formatDate, formatNumber, formatTime } from '../format';
import { LoadError, Skeleton } from '../components';
import { useLoad } from '../useLoad';
import { Bars, Block, Columns, minutes, Stat, StatGrid } from './AdminParts';

const FUNNEL: Record<string, string> = {
  registered: 'Зашли в бота',
  onboarded: 'Прошли знакомство',
  program: 'Есть программа',
  first_workout: 'Первая тренировка',
  three_workouts: 'Три тренировки и больше',
  came_back: 'Тренировались в двух неделях',
  second_in_week: 'Вторая тренировка в первые 7 дней',
};

const PATH_STEPS: Record<string, string> = {
  hello: 'Знакомство',
  profile: 'Вес и рост',
  program: 'Программа',
  history: 'История',
  icon: 'Иконка на экране',
  first_workout: 'Первая тренировка',
  article: 'Статья',
  second_workout: 'Вторая тренировка',
  reminder: 'Напоминание',
  review: 'Первый разбор',
};

const OUTCOMES: Record<string, string> = {
  accepted: 'Приняли',
  up: 'Взяли больше',
  down: 'Взяли меньше',
  skipped: 'Пропустили',
  none: 'Не ответили',
};

const REPLACE: Record<string, string> = {
  pain: 'Болит',
  busy: 'Занято',
  no_equipment: 'Нет инвентаря',
  dislike: 'Не нравится',
  other: 'Другое',
};

const EVENTS: Record<string, string> = {
  tour_start: 'Начали карусель',
  tour_skip: 'Пропустили карусель',
  tour_done: 'Дошли до конца карусели',
  onboarding_done: 'Закончили знакомство',
};

const day = (moment: string) => formatDate(moment.slice(0, 10));
const weekLabel = (start: string) => start.slice(8, 10);
const named = (items: { key: string; count: number }[], names: Record<string, string> = {}) =>
  items.map((item) => ({ key: item.key, label: names[item.key] ?? item.key, value: item.count }));

export function Overview({ stats }: { stats: AdminStats }) {
  const weeks = stats.weekly;
  return (
    <>
      <Block title="Сейчас" hint="Тренировка открыта, но не закрыта: считаем до четырёх часов.">
        {stats.training_now.length === 0 ? (
          <p className="hint">Никто не тренируется.</p>
        ) : (
          <ul className="admin-bars">
            {stats.training_now.map((item, i) => (
              <li key={i}>
                <span className="admin-bar-label">{item.name}</span>
                <span />
                <b>{item.minutes} мин</b>
              </li>
            ))}
          </ul>
        )}
      </Block>
      <StatGrid>
        <Stat value={stats.users_total} caption="Людей" note={`+${stats.users_new} за период`} />
        <Stat
          value={stats.active_week}
          caption="Заходили за неделю"
          note={`${stats.active_today} за сутки`}
        />
        <Stat
          value={stats.workouts_period}
          caption="Тренировок"
          note={`${stats.workouts_total} всего`}
        />
        <Stat value={stats.sets_period} caption="Подходов" note={`${stats.sets_total} всего`} />
        <Stat
          value={stats.adherence == null ? '—' : `${stats.adherence}%`}
          caption="Держатся плана"
          note="за 4 недели"
        />
        <Stat value={minutes(stats.avg_minutes)} caption="Средняя тренировка" />
      </StatGrid>
      {(stats.at_risk > 0 || stats.pending_requests > 0 || stats.feedback_week > 0) && (
        <Block title="Внимание">
          <p>
            {stats.at_risk > 0 && (
              <>
                Под риском ухода: <b>{stats.at_risk}</b>.{' '}
              </>
            )}
            {stats.pending_requests > 0 && (
              <>
                Ждут доступа: <b>{stats.pending_requests}</b>.{' '}
              </>
            )}
            {stats.feedback_week > 0 && (
              <>
                Обращений за неделю: <b>{stats.feedback_week}</b>.
              </>
            )}
          </p>
        </Block>
      )}
      <Block
        title="Тренировки по неделям"
        hint="Цифры под столбцами: число месяца, когда неделя началась."
      >
        <Columns
          values={weeks.map((w) => w.workouts)}
          labels={weeks.map((w) => weekLabel(w.week_start))}
        />
      </Block>
      <Block title="Новые люди по неделям">
        <Columns
          values={weeks.map((w) => w.new_users)}
          labels={weeks.map((w) => weekLabel(w.week_start))}
        />
      </Block>
      <Block title="Тренировались за неделю">
        <Columns
          values={weeks.map((w) => w.active_users)}
          labels={weeks.map((w) => weekLabel(w.week_start))}
        />
      </Block>
    </>
  );
}

export function Funnel({ stats }: { stats: AdminStats }) {
  const total = stats.funnel[0]?.count || 1;
  return (
    <>
      <Block title="Путь человека" hint="Сколько дошло до каждого шага, от всех зашедших.">
        <Bars
          rows={stats.funnel.map((item) => ({
            key: item.key,
            label: FUNNEL[item.key] ?? item.key,
            value: item.count,
          }))}
          format={(value) => `${value} · ${Math.round((value / total) * 100)}%`}
        />
      </Block>
      <Block
        title="Знакомство и карусель"
        hint="Сколько разных людей, за период. События пишутся с этой версии."
      >
        <Bars rows={named(stats.tour, EVENTS)} />
        <h3 className="label">Дошли до шага вопросов</h3>
        <Bars
          rows={named(stats.onboarding_steps).map((r) => ({ ...r, label: `Шаг ${r.label}` }))}
        />
      </Block>
      <Block
        title="Путь к первому разбору"
        hint="Сколько разных людей прошли каждый шаг и сколько отложили («Позже»), за период."
      >
        <Bars rows={named(stats.path_done, PATH_STEPS)} />
        <h3 className="label">Отложили</h3>
        <Bars rows={named(stats.path_skipped, PATH_STEPS)} />
      </Block>
      <Block title="Заходы по дням" hint="Сколько людей открыло приложение, 14 дней.">
        <Columns
          values={stats.daily_opens.map((d) => d.count)}
          labels={stats.daily_opens.map((d) => d.key.slice(8, 10))}
        />
      </Block>
    </>
  );
}

export function Time({ stats }: { stats: AdminStats }) {
  const planned = stats.planned_minutes;
  const real = stats.real_minutes;
  const ratio = planned && real ? real / planned : null;
  return (
    <>
      <Block
        title="План и жизнь"
        hint={`Оценка движка для тех же тренировок (${stats.compared_workouts} шт., без кардио) и сколько они заняли по первому и последнему подходу.`}
      >
        {planned == null || real == null ? (
          <p className="hint">Пока мало тренировок.</p>
        ) : (
          <>
            <Bars
              rows={[
                { key: 'plan', label: 'По расчёту', value: planned },
                { key: 'real', label: 'На деле', value: real },
              ]}
              format={minutes}
            />
            {ratio && (
              <p>
                На деле {ratio >= 1 ? 'дольше' : 'быстрее'} расчёта в{' '}
                <b>{formatNumber(Math.round(ratio * 100) / 100)}</b> раза. Автоматически ничего не
                меняется: смотрим.
              </p>
            )}
          </>
        )}
      </Block>
      <Block
        title="Сколько занимает упражнение"
        hint="От конца прошлого упражнения до конца этого, среднее. Только из библиотеки."
      >
        <Bars
          rows={stats.exercise_times.map((item) => ({
            key: item.name,
            label: `${item.name} (${item.count})`,
            value: item.avg_minutes,
          }))}
          format={(value) => `${formatNumber(Math.round(value * 10) / 10)} мин`}
        />
      </Block>
    </>
  );
}

export function Quality({ stats }: { stats: AdminStats }) {
  return (
    <>
      <Block title="Что люди делают с подсказками" hint="За период.">
        <Bars rows={named(stats.suggestion_outcomes, OUTCOMES)} />
      </Block>
      <Block title="Чаще всего подсказка объясняется так" hint="Главная причина по её коду.">
        <Bars rows={named(stats.suggestion_reasons)} />
      </Block>
      <Block title="Почему меняют упражнение">
        <Bars rows={named(stats.replace_reasons, REPLACE)} />
      </Block>
      <Block title="Что меняют чаще всего">
        <Bars rows={named(stats.replaced_exercises)} />
      </Block>
      <Block title="Где болит">
        <Bars rows={named(stats.pain_areas)} />
      </Block>
    </>
  );
}

/** What the bot's questions brought: who answered what, and which problem leads. */
export function Survey({ withoutMe }: { withoutMe: boolean }) {
  const load = useCallback(() => getAdminSurvey(withoutMe), [withoutMe]);
  const { data, error, reload } = useLoad(load);
  if (error !== undefined) return <LoadError onRetry={reload} />;
  if (!data) return <Skeleton />;
  const ellisTotal = data.ellis.very + data.ellis.somewhat + data.ellis.nothing;
  const sent = data.touches.reduce((sum, touch) => sum + touch.sent, 0);
  return (
    <>
      <Block
        title="Что лечить первым"
        hint="Сколько ответов указывают на каждую из шести проблем (business.md 2.13). Пока людей мало, это повод для разговора, а не вывод."
      >
        <Bars
          rows={data.problems.map((item) => ({
            key: `${item.number}`,
            label: `${item.number}. ${item.name}`,
            value: item.count,
          }))}
          empty="Ответов пока нет."
        />
      </Block>
      <Block
        title="Тест Эллиса"
        hint="«Очень расстроюсь» — доля от ответивших на 21-й день. Спрашиваем только тех, кто ещё тренируется, поэтому цифра завышена: рядом доля от всех, кто начал. Продукт нужен, если ≥ 40 %."
      >
        {ellisTotal === 0 ? (
          <p className="hint">Пока никто не ответил.</p>
        ) : (
          <StatGrid>
            <Stat
              value={`${Math.round((data.ellis.very / ellisTotal) * 100)} %`}
              caption="«Очень» от ответивших"
              note={`${data.ellis.very} из ${ellisTotal}`}
            />
            <Stat
              value={
                data.ellis.started === 0
                  ? '—'
                  : `${Math.round((data.ellis.very / data.ellis.started) * 100)} %`
              }
              caption="«Очень» от всех начавших"
              note={`${data.ellis.very} из ${data.ellis.started}`}
            />
          </StatGrid>
        )}
      </Block>
      <Block
        title="Отправлено и ответили"
        hint={`Ответ — хотя бы одна нажатая кнопка. Отказались от опроса: ${data.off}.`}
      >
        {sent === 0 ? (
          <p className="hint">Вопросы ещё никому не отправлялись.</p>
        ) : (
          <ul className="admin-bars">
            {data.touches.map((touch) => (
              <li key={touch.label}>
                <span className="admin-bar-label">{touch.label}</span>
                <small className="hint">
                  {touch.sent === 0 ? '' : `${Math.round((touch.answered / touch.sent) * 100)} %`}
                </small>
                <b>
                  {touch.answered} из {touch.sent}
                </b>
              </li>
            ))}
          </ul>
        )}
      </Block>
      {data.questions.map((question) => (
        <Block
          key={`${question.touch}-${question.question}`}
          title={question.question}
          hint={question.touch_label}
        >
          <Bars
            rows={question.choices.map((choice) => ({
              key: choice.label,
              label: choice.label,
              value: choice.count,
            }))}
            empty="Пока пусто."
          />
        </Block>
      ))}
      <Block title="Ответы своими словами">
        {data.texts.length === 0 && <p className="hint">Пока ничего нет.</p>}
        {data.texts.map((item, i) => (
          <div key={i} className="admin-feedback">
            <small className="hint">
              {item.name}, {item.touch_label}, {day(item.created_at)} {formatTime(item.created_at)}
              {item.choice ? `, «${item.choice}»` : ''}
            </small>
            <p>{item.text}</p>
          </div>
        ))}
      </Block>
    </>
  );
}

export function Health({ stats }: { stats: AdminStats }) {
  const { data: requests } = useLoad(getAdminAccessRequests);
  return (
    <>
      <StatGrid>
        <Stat
          value={`${formatNumber(Math.round(stats.db_megabytes * 10) / 10)} МБ`}
          caption="База"
        />
        <Stat value={stats.reminders_on} caption="Напоминания включены" />
        <Stat value={stats.reminders_sent_week} caption="Сообщений об отдыхе за неделю" />
        <Stat value={stats.pending_requests} caption="Ждут доступа" />
      </StatGrid>
      <Block title="Заявки на доступ" hint="Решение принимается кнопками в боте.">
        {!requests || requests.length === 0 ? (
          <p className="hint">Заявок нет.</p>
        ) : (
          <ul className="admin-bars">
            {requests.map((r) => (
              <li key={r.telegram_id}>
                <span className="admin-bar-label">
                  {r.first_name}
                  {r.username ? ` @${r.username}` : ''}
                </span>
                <small className="hint">{day(r.created_at)}</small>
                <b>
                  {{ pending: 'ждёт', approved: 'принят', denied: 'отклонён' }[r.status] ??
                    r.status}
                </b>
              </li>
            ))}
          </ul>
        )}
      </Block>
    </>
  );
}

export function Feedbacks({ overview }: { overview: AdminOverview }) {
  return (
    <Block title="Обращения">
      {overview.feedback.length === 0 && <p className="hint">Пока ничего нет.</p>}
      {overview.feedback.map((item) => (
        <div key={item.id} className="admin-feedback">
          <small className="hint">
            {{ bug: 'Ошибка', idea: 'Идея', question: 'Вопрос' }[item.kind] ?? item.kind},{' '}
            {item.user_name}, {day(item.created_at)} {formatTime(item.created_at)}, версия{' '}
            {item.app_version}
          </small>
          <p>{item.text}</p>
        </div>
      ))}
    </Block>
  );
}
