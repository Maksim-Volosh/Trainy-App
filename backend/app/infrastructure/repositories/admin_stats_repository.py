# ruff: noqa: E501  (long SQL lines read better unbroken)
from collections import defaultdict
from collections.abc import Sequence
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.admin_stats import (
    AccessRequestRow,
    AdminStats,
    CountItem,
    ExerciseTime,
    PersonDetail,
    PersonRow,
    TrainingNow,
    WeekPoint,
)
from app.domain.interfaces.admin_stats_repository import IAdminStatsRepository
from app.engine.config import EngineConfig
from app.engine.day_plan import DayItem, estimate_seconds

# A workout nobody closed is not "training now" after this long.
_NOW_HOURS = 4
_WEEKS = 12
_ADHERENCE_DAYS = 28
_LONG_GONE_DAYS = 7
_QUIT_AFTER_DAYS = 14
_FALLING_BELOW = 40
_TOP = 10
# Real lengths outside these are a forgotten workout or a mis-tap, not a pace.
_MIN_WORKOUT_SECONDS = 5 * 60
_MAX_WORKOUT_SECONDS = _NOW_HOURS * 3600
_MIN_EXERCISE_SECONDS = 30
_MAX_EXERCISE_SECONDS = 30 * 60

_USERS = "SELECT id FROM users WHERE telegram_id <> ALL(CAST(:ex AS bigint[]))"


def _items(rows: Sequence[Any]) -> list[CountItem]:
    return [CountItem(str(r[0]), int(r[1])) for r in rows]


def _week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _risk(row: Any, today: date, adherence: int | None, workouts: int) -> str | None:
    last_seen: datetime | None = row.last_seen_at
    last_workout: date | None = row.last_workout_on
    seen_days = (today - last_seen.date()).days if last_seen else None
    joined_days = (today - row.created_at.date()).days
    if 0 < workouts <= 2 and (
        last_workout is None or (today - last_workout).days > _QUIT_AFTER_DAYS
    ):
        return "quit"
    if joined_days > _LONG_GONE_DAYS and (seen_days is None or seen_days > _LONG_GONE_DAYS):
        return "gone"
    if adherence is not None and adherence < _FALLING_BELOW:
        return "falling"
    return None


class AdminStatsRepository(IAdminStatsRepository):
    def __init__(self, session: AsyncSession, config: EngineConfig) -> None:
        self._session = session
        self._config = config

    async def _rows(self, sql: str, **params: Any) -> list[Any]:
        return list((await self._session.execute(text(sql), params)).all())

    async def _one(self, sql: str, **params: Any) -> Any:
        return (await self._session.execute(text(sql), params)).one()

    # --- time of workouts: real against the estimate ---

    async def _workout_times(
        self, since: date, excluded: list[int], only_user: int | None = None
    ) -> list[tuple[int, float, float | None]]:
        """(user, real seconds, estimated seconds or None for a cardio workout)."""
        workouts = await self._rows(
            f"""
            SELECT w.id, w.user_id,
                   EXTRACT(EPOCH FROM (max(s.done_at) - w.started_at)) AS real
            FROM workouts w
            JOIN workout_exercises we ON we.workout_id = w.id
            JOIN sets s ON s.workout_exercise_id = we.id
            WHERE w.source <> 'import' AND w.started_at IS NOT NULL AND s.done_at IS NOT NULL
              AND w.performed_on >= CAST(:since AS date)
              AND w.user_id IN ({_USERS})
              AND (CAST(:only AS int) IS NULL OR w.user_id = CAST(:only AS int))
            GROUP BY w.id, w.user_id, w.started_at
            """,
            since=since,
            ex=excluded,
            only=only_user,
        )
        workouts = [w for w in workouts if _MIN_WORKOUT_SECONDS <= w.real <= _MAX_WORKOUT_SECONDS]
        if not workouts:
            return []
        parts = await self._rows(
            """
            SELECT we.workout_id, we.position, we.superset_group, we.rest_seconds,
                   e.is_compound, e.record_type,
                   count(s.id) FILTER (WHERE s.type <> 'warmup') AS work,
                   count(s.id) FILTER (WHERE s.type = 'warmup') AS warm
            FROM workout_exercises we
            JOIN exercises e ON e.id = we.exercise_id
            JOIN sets s ON s.workout_exercise_id = we.id
            WHERE we.workout_id = ANY(CAST(:ids AS int[]))
            GROUP BY we.id, e.is_compound, e.record_type
            ORDER BY we.workout_id, we.position
            """,
            ids=[w.id for w in workouts],
        )
        by_workout: dict[int, list[Any]] = defaultdict(list)
        for part in parts:
            by_workout[part.workout_id].append(part)
        result: list[tuple[int, float, float | None]] = []
        for w in workouts:
            rows = by_workout[w.id]
            if any(r.record_type == "cardio" for r in rows):
                result.append((w.user_id, float(w.real), None))
                continue
            items = [
                DayItem(
                    r.position,
                    r.work,
                    r.rest_seconds
                    or (
                        self._config.short_rest_compound
                        if r.is_compound
                        else self._config.short_rest_isolation
                    ),
                    r.warm,
                    r.is_compound,
                    None,
                    (),
                    (),
                    r.superset_group,
                )
                for r in rows
            ]
            estimate = estimate_seconds(items, self._config)
            result.append((w.user_id, float(w.real), float(estimate) if estimate else None))
        return result

    # --- people ---

    async def _adherence(self, today: date) -> dict[int, int]:
        rows = await self._rows(
            """
            WITH win AS (
                SELECT u.id AS uid, d::date AS d
                FROM users u, generate_series(
                    GREATEST(u.created_at::date, CAST(:today AS date) - CAST(:span AS int)),
                    CAST(:today AS date) - 1, interval '1 day') d
            ), planned AS (
                SELECT w.uid, count(*) AS n
                FROM win w
                JOIN programs p ON p.user_id = w.uid AND p.is_active AND p.schedule = 'weekdays'
                JOIN program_days pd ON pd.program_id = p.id
                WHERE EXTRACT(isodow FROM w.d)::int = ANY(pd.weekdays)
                GROUP BY w.uid
            ), done AS (
                SELECT user_id AS uid, count(DISTINCT performed_on) AS n
                FROM workouts
                WHERE source <> 'import'
                  AND performed_on BETWEEN CAST(:today AS date) - CAST(:span AS int) AND CAST(:today AS date) - 1
                GROUP BY user_id
            )
            SELECT p.uid, p.n AS planned, COALESCE(d.n, 0) AS done
            FROM planned p LEFT JOIN done d ON d.uid = p.uid
            """,
            today=today,
            span=_ADHERENCE_DAYS,
        )
        return {r.uid: min(100, round(100 * r.done / r.planned)) for r in rows if r.planned}

    async def _people_rows(self, now: datetime, where: str, **params: Any) -> list[PersonRow]:
        today = now.date()
        rows = await self._rows(
            f"""
            SELECT u.id, u.telegram_id, u.first_name, u.language, u.created_at, u.last_seen_at,
                   COALESCE(u.profile->>'onboarded', 'false') = 'true' AS onboarded,
                   (SELECT p.name FROM programs p WHERE p.user_id = u.id AND p.is_active
                    ORDER BY p.id DESC LIMIT 1) AS program_name,
                   (SELECT count(*) FROM workouts w
                    WHERE w.user_id = u.id AND w.source <> 'import') AS workouts,
                   (SELECT count(*) FROM sets s
                    JOIN workout_exercises we ON we.id = s.workout_exercise_id
                    JOIN workouts w ON w.id = we.workout_id
                    WHERE w.user_id = u.id AND w.source <> 'import') AS sets,
                   (SELECT max(w.performed_on) FROM workouts w
                    WHERE w.user_id = u.id AND w.source <> 'import') AS last_workout_on
            FROM users u
            WHERE {where}
            ORDER BY COALESCE(u.last_seen_at, u.created_at) DESC
            """,
            **params,
        )
        adherence = await self._adherence(today)
        people = []
        for r in rows:
            share = adherence.get(r.id)
            people.append(
                PersonRow(
                    id=r.id,
                    telegram_id=r.telegram_id,
                    first_name=r.first_name,
                    language=r.language,
                    joined_at=r.created_at,
                    last_seen_at=r.last_seen_at,
                    onboarded=r.onboarded,
                    program_name=r.program_name,
                    workouts=r.workouts,
                    sets=r.sets,
                    last_workout_on=r.last_workout_on,
                    adherence=share,
                    risk=_risk(r, today, share, r.workouts),
                )
            )
        return people

    async def people(self, now: datetime, excluded: frozenset[int]) -> list[PersonRow]:
        return await self._people_rows(
            now, "u.telegram_id <> ALL(CAST(:ex AS bigint[]))", ex=sorted(excluded)
        )

    async def person(self, now: datetime, user_id: int) -> PersonDetail | None:
        found = await self._people_rows(now, "u.id = :uid", uid=user_id)
        if not found:
            return None
        person = found[0]
        today = now.date()
        first = _week_start(today) - timedelta(weeks=7)
        weeks = await self._weekly(first, today, [], user_id)
        times = await self._workout_times(first, [], user_id)
        real = [t[1] for t in times]
        paired = [(t[1], t[2]) for t in times if t[2]]
        counts = await self._one(
            """
            SELECT
              (SELECT count(*) FROM workout_exercises we
               JOIN workouts w ON w.id = we.workout_id
               WHERE w.user_id = :uid AND we.replace_reason IS NOT NULL) AS replaced,
              (SELECT count(*) FROM limits WHERE user_id = :uid) AS pains,
              (SELECT count(*) FROM feedback WHERE user_id = :uid) AS feedback,
              (SELECT count(*) FROM events
               WHERE user_id = :uid AND created_at >= CAST(:now AS timestamptz) - interval '7 days'
              ) AS events_week,
              (SELECT COALESCE(coach->>'reminder', 'false') = 'true'
               FROM users WHERE id = :uid) AS reminder
            """,
            uid=user_id,
            now=now,
        )
        return PersonDetail(
            person=person,
            weeks=weeks,
            avg_minutes=sum(real) / len(real) / 60 if real else None,
            pace=sum(p[0] for p in paired) / sum(p[1] for p in paired if p[1]) if paired else None,
            replaced=counts.replaced,
            pains=counts.pains,
            feedback=counts.feedback,
            events_week=counts.events_week,
            reminder=counts.reminder,
        )

    # --- weekly series ---

    async def _weekly(
        self, first: date, last: date, excluded: list[int], only_user: int | None = None
    ) -> list[WeekPoint]:
        filt = f"""user_id IN ({_USERS})
                   AND (CAST(:only AS int) IS NULL OR user_id = CAST(:only AS int))"""
        params = {"first": first, "ex": excluded, "only": only_user}
        w = await self._rows(
            f"""SELECT date_trunc('week', performed_on)::date AS wk,
                       count(*) AS n, count(DISTINCT user_id) AS users
                FROM workouts
                WHERE source <> 'import' AND performed_on >= CAST(:first AS date) AND {filt}
                GROUP BY wk""",
            **params,
        )
        s = await self._rows(
            f"""SELECT date_trunc('week', w.performed_on)::date AS wk, count(s.id) AS n
                FROM sets s
                JOIN workout_exercises we ON we.id = s.workout_exercise_id
                JOIN workouts w ON w.id = we.workout_id
                WHERE w.source <> 'import' AND w.performed_on >= CAST(:first AS date)
                  AND w.user_id IN ({_USERS})
                  AND (CAST(:only AS int) IS NULL OR w.user_id = CAST(:only AS int))
                GROUP BY wk""",
            **params,
        )
        n = await self._rows(
            f"""SELECT date_trunc('week', created_at)::date AS wk, count(*) AS n
                FROM users
                WHERE created_at >= CAST(:first AS date) AND id IN ({_USERS})
                  AND (CAST(:only AS int) IS NULL OR id = CAST(:only AS int))
                GROUP BY wk""",
            **params,
        )
        workouts = {r.wk: (r.n, r.users) for r in w}
        sets = {r.wk: r.n for r in s}
        new = {r.wk: r.n for r in n}
        points = []
        start = _week_start(first)
        week = start
        horizon = _week_start(last)
        while week <= horizon:
            points.append(
                WeekPoint(
                    week,
                    new.get(week, 0),
                    workouts.get(week, (0, 0))[1],
                    workouts.get(week, (0, 0))[0],
                    sets.get(week, 0),
                )
            )
            week += timedelta(weeks=1)
        return points

    # --- the whole picture ---

    async def stats(self, now: datetime, days: int, excluded: frozenset[int]) -> AdminStats:
        ex = sorted(excluded)
        today = now.date()
        since = today - timedelta(days=days)
        base = await self._one(
            f"""
            SELECT
              (SELECT count(*) FROM users WHERE id IN ({_USERS})) AS users_total,
              (SELECT count(*) FROM users WHERE id IN ({_USERS})
                 AND created_at >= CAST(:now AS timestamptz) - make_interval(days => CAST(:days AS int))) AS users_new,
              (SELECT count(*) FROM users WHERE id IN ({_USERS})
                 AND last_seen_at >= CAST(:now AS timestamptz) - interval '1 day') AS active_today,
              (SELECT count(*) FROM users WHERE id IN ({_USERS})
                 AND last_seen_at >= CAST(:now AS timestamptz) - interval '7 days') AS active_week,
              (SELECT count(*) FROM workouts WHERE source <> 'import'
                 AND user_id IN ({_USERS})) AS workouts_total,
              (SELECT count(*) FROM workouts WHERE source <> 'import'
                 AND performed_on >= CAST(:since AS date)
                 AND user_id IN ({_USERS})) AS workouts_period,
              (SELECT count(*) FROM sets s
                 JOIN workout_exercises we ON we.id = s.workout_exercise_id
                 JOIN workouts w ON w.id = we.workout_id
                 WHERE w.source <> 'import' AND w.user_id IN ({_USERS})) AS sets_total,
              (SELECT count(*) FROM sets s
                 JOIN workout_exercises we ON we.id = s.workout_exercise_id
                 JOIN workouts w ON w.id = we.workout_id
                 WHERE w.source <> 'import' AND w.performed_on >= CAST(:since AS date)
                   AND w.user_id IN ({_USERS})) AS sets_period,
              (SELECT pg_database_size(current_database()) / 1048576.0) AS db_mb,
              (SELECT count(*) FROM users WHERE id IN ({_USERS})
                 AND COALESCE(coach->>'reminder', 'false') = 'true') AS reminders_on,
              (SELECT count(*) FROM rest_messages WHERE sent_at >= CAST(:now AS timestamptz) - interval '7 days'
                 AND user_id IN ({_USERS})) AS reminders_sent,
              (SELECT count(*) FROM feedback WHERE created_at >= CAST(:now AS timestamptz) - interval '7 days'
                 AND user_id IN ({_USERS})) AS feedback_week,
              (SELECT count(*) FROM access_requests WHERE status = 'pending') AS pending
            """,
            ex=ex,
            now=now,
            days=days,
            since=since,
        )
        funnel = await self._one(
            f"""
            SELECT count(*) AS registered,
              count(*) FILTER (WHERE COALESCE(profile->>'onboarded', 'false') = 'true') AS onboarded,
              count(*) FILTER (WHERE EXISTS (SELECT 1 FROM programs p WHERE p.user_id = u.id)) AS program,
              count(*) FILTER (WHERE wk.n >= 1) AS first_workout,
              count(*) FILTER (WHERE wk.n >= 3) AS three_workouts,
              count(*) FILTER (WHERE wk.weeks >= 2) AS came_back,
              count(*) FILTER (WHERE wk.n >= 2
                AND wk.second_on <= wk.first_on + 7) AS second_in_week
            FROM users u
            LEFT JOIN LATERAL (
              SELECT count(*) AS n, count(DISTINCT date_trunc('week', performed_on)) AS weeks,
                min(performed_on) AS first_on,
                (array_agg(performed_on ORDER BY performed_on))[2] AS second_on
              FROM workouts w WHERE w.user_id = u.id AND w.source <> 'import'
            ) wk ON true
            WHERE u.id IN ({_USERS})
            """,
            ex=ex,
        )
        now_rows = await self._rows(
            f"""
            SELECT first_name, EXTRACT(EPOCH FROM (CAST(:now AS timestamptz) - started_at)) AS secs
            FROM workouts w JOIN users u ON u.id = w.user_id
            WHERE w.finished_at IS NULL AND w.source <> 'import' AND w.started_at IS NOT NULL
              AND w.started_at > CAST(:now AS timestamptz) - make_interval(hours => CAST(:hours AS int))
              AND w.user_id IN ({_USERS})
            ORDER BY w.started_at
            """,
            ex=ex,
            now=now,
            hours=_NOW_HOURS,
        )
        times = await self._workout_times(since, ex)
        real = [t[1] for t in times]
        paired = [t for t in times if t[2]]
        exercise_rows = await self._rows(
            f"""
            WITH last AS (
              SELECT w.id AS wid, we.exercise_id, we.position, w.started_at,
                     max(s.done_at) AS done
              FROM workouts w
              JOIN workout_exercises we ON we.workout_id = w.id
              JOIN sets s ON s.workout_exercise_id = we.id
              WHERE w.source <> 'import' AND w.started_at IS NOT NULL AND s.done_at IS NOT NULL
                AND w.performed_on >= CAST(:since AS date) AND w.user_id IN ({_USERS})
              GROUP BY w.id, we.id, we.exercise_id, we.position, w.started_at
            ), spans AS (
              SELECT exercise_id,
                     EXTRACT(EPOCH FROM (done - COALESCE(
                       lag(done) OVER (PARTITION BY wid ORDER BY position), started_at))) AS secs
              FROM last
            )
            SELECT e.name_ru, count(*) AS n, avg(secs) AS avg_secs
            FROM spans JOIN exercises e ON e.id = spans.exercise_id
            WHERE e.owner_id IS NULL AND secs BETWEEN CAST(:lo AS int) AND CAST(:hi AS int)
            GROUP BY e.id, e.name_ru
            ORDER BY n DESC, e.name_ru
            LIMIT 15
            """,
            ex=ex,
            since=since,
            lo=_MIN_EXERCISE_SECONDS,
            hi=_MAX_EXERCISE_SECONDS,
        )
        outcomes = await self._rows(
            f"""SELECT COALESCE(outcome, 'none'), count(*) FROM suggestions
                WHERE created_at >= CAST(:since AS date) AND user_id IN ({_USERS})
                GROUP BY 1 ORDER BY 2 DESC""",
            ex=ex,
            since=since,
        )
        reasons = await self._rows(
            f"""SELECT decision->>'main', count(*) FROM suggestions
                WHERE created_at >= CAST(:since AS date) AND user_id IN ({_USERS})
                  AND decision->>'main' IS NOT NULL
                GROUP BY 1 ORDER BY 2 DESC LIMIT CAST(:top AS int)""",
            ex=ex,
            since=since,
            top=_TOP,
        )
        replaced = await self._rows(
            f"""SELECT we.replace_reason, count(*) FROM workout_exercises we
                JOIN workouts w ON w.id = we.workout_id
                WHERE we.replace_reason IS NOT NULL AND w.performed_on >= CAST(:since AS date)
                  AND w.user_id IN ({_USERS})
                GROUP BY 1 ORDER BY 2 DESC""",
            ex=ex,
            since=since,
        )
        pains = await self._rows(
            f"""SELECT area, count(*) FROM limits
                WHERE created_at >= CAST(:since AS date) AND user_id IN ({_USERS})
                GROUP BY 1 ORDER BY 2 DESC""",
            ex=ex,
            since=since,
        )
        top_replaced = await self._rows(
            f"""SELECT e.name_ru, count(*) FROM workout_exercises we
                JOIN workouts w ON w.id = we.workout_id
                JOIN exercises e ON e.id = we.replaced_exercise_id
                WHERE e.owner_id IS NULL AND w.performed_on >= CAST(:since AS date)
                  AND w.user_id IN ({_USERS})
                GROUP BY e.id, e.name_ru ORDER BY 2 DESC, 1 LIMIT CAST(:top AS int)""",
            ex=ex,
            since=since,
            top=_TOP,
        )
        opens = await self._rows(
            f"""SELECT created_at::date::text AS d, count(DISTINCT user_id) FROM events
                WHERE name = 'app_open' AND created_at >= CAST(:now AS timestamptz) - interval '14 days'
                  AND user_id IN ({_USERS})
                GROUP BY 1 ORDER BY 1""",
            ex=ex,
            now=now,
        )
        tour = await self._rows(
            f"""SELECT name, count(DISTINCT user_id) FROM events
                WHERE name IN ('tour_start', 'tour_skip', 'tour_done', 'onboarding_done')
                  AND created_at >= CAST(:since AS date) AND user_id IN ({_USERS})
                GROUP BY 1 ORDER BY 1""",
            ex=ex,
            since=since,
        )
        steps = await self._rows(
            f"""SELECT detail, count(DISTINCT user_id) FROM events
                WHERE name = 'onboarding_step' AND detail IS NOT NULL
                  AND created_at >= CAST(:since AS date) AND user_id IN ({_USERS})
                GROUP BY 1 ORDER BY length(detail), detail""",
            ex=ex,
            since=since,
        )
        path_done = await self._rows(
            f"""SELECT detail, count(DISTINCT user_id) FROM events
                WHERE name = 'path_step_done' AND detail IS NOT NULL
                  AND created_at >= CAST(:since AS date) AND user_id IN ({_USERS})
                GROUP BY 1 ORDER BY 2 DESC, 1""",
            ex=ex,
            since=since,
        )
        path_skipped = await self._rows(
            f"""SELECT detail, count(DISTINCT user_id) FROM events
                WHERE name = 'path_skip' AND detail IS NOT NULL
                  AND created_at >= CAST(:since AS date) AND user_id IN ({_USERS})
                GROUP BY 1 ORDER BY 2 DESC, 1""",
            ex=ex,
            since=since,
        )
        weekly = await self._weekly(_week_start(today) - timedelta(weeks=_WEEKS - 1), today, ex)
        people = await self.people(now, excluded)
        shares = [p.adherence for p in people if p.adherence is not None]
        return AdminStats(
            days=days,
            users_total=base.users_total,
            users_new=base.users_new,
            active_today=base.active_today,
            active_week=base.active_week,
            workouts_total=base.workouts_total,
            workouts_period=base.workouts_period,
            sets_total=base.sets_total,
            sets_period=base.sets_period,
            avg_minutes=sum(real) / len(real) / 60 if real else None,
            avg_sets_per_workout=(
                base.sets_period / base.workouts_period if base.workouts_period else None
            ),
            adherence=round(sum(shares) / len(shares)) if shares else None,
            planned_minutes=sum(t[2] or 0 for t in paired) / len(paired) / 60 if paired else None,
            real_minutes=sum(t[1] for t in paired) / len(paired) / 60 if paired else None,
            compared_workouts=len(paired),
            training_now=[TrainingNow(r.first_name, int(r.secs // 60)) for r in now_rows],
            funnel=[
                CountItem(k, funnel._mapping[k])
                for k in (
                    "registered",
                    "onboarded",
                    "program",
                    "first_workout",
                    "three_workouts",
                    "came_back",
                    "second_in_week",
                )
            ],
            weekly=weekly[-_WEEKS:],
            exercise_times=[
                ExerciseTime(r.name_ru, r.n, float(r.avg_secs) / 60) for r in exercise_rows
            ],
            suggestion_outcomes=_items(outcomes),
            suggestion_reasons=_items(reasons),
            replace_reasons=_items(replaced),
            pain_areas=_items(pains),
            replaced_exercises=_items(top_replaced),
            daily_opens=_items(opens),
            tour=_items(tour),
            onboarding_steps=_items(steps),
            path_done=_items(path_done),
            path_skipped=_items(path_skipped),
            at_risk=sum(p.risk is not None for p in people),
            pending_requests=base.pending,
            db_megabytes=float(base.db_mb),
            reminders_on=base.reminders_on,
            reminders_sent_week=base.reminders_sent,
            feedback_week=base.feedback_week,
        )

    async def access_requests(self, limit: int) -> list[AccessRequestRow]:
        rows = await self._rows(
            """SELECT telegram_id, first_name, username, status, created_at
               FROM access_requests ORDER BY created_at DESC LIMIT CAST(:limit AS int)""",
            limit=limit,
        )
        return [
            AccessRequestRow(r.telegram_id, r.first_name, r.username, r.status, r.created_at)
            for r in rows
        ]
