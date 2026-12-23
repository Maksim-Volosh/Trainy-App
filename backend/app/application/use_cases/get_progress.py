from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from app.domain.entities.exercise import RecordType
from app.domain.entities.workout import WorkoutEntity
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.even_targets import even_targets_on
from app.domain.services.journal import (
    Performance,
    body_of,
    map_performance_to_session,
    map_set_to_fact,
    performances,
    progress_of,
)
from app.domain.services.stage import Stage, active_program
from app.engine.config import EngineConfig
from app.engine.progress import Point, Progress, Status
from app.engine.reasons import Reason, ReasonCode
from app.engine.records import estimate_max
from app.engine.stage import PriorBest, prior_best
from app.engine.trend import RepsTrend, reps_trend, shown_status
from app.engine.types import Kind

# The screen always looks this far back, the current week included.
WEEKS = 8
# The current stage, since the latest long pause, or the whole history.
Scope = Literal["stage", "all"]


@dataclass(frozen=True)
class Result:
    weight: Decimal
    reps: int
    performed_on: date


@dataclass(frozen=True)
class ExerciseProgress:
    exercise_id: int
    name: str
    status: Status
    since: date | None  # of a decline or of standing still
    before: Result | None  # None while there is nothing to compare with
    after: Result
    workouts: int  # with the exercise, in what is judged
    prior: PriorBest | None  # the best set before the stage
    reasons: tuple[Reason, ...]  # only where it is not growing
    level: Decimal | None = None  # the typical result now, as a weight for one repetition
    sessions: int = 0  # all workouts with the exercise, however few
    first: Result | None = None  # the best set of the first of them: the point to count from
    # Only with even targets on; without them the status is shown as it is.
    reps_trend: RepsTrend | None = None
    shown_status: Status = Status.LOW_DATA


@dataclass(frozen=True)
class Week:
    start: date
    workouts: int


@dataclass(frozen=True)
class ProgressOverview:
    weeks: list[Week]  # oldest first
    exercises: list[ExerciseProgress]  # the latest done first
    stage_start: date | None  # None: there was no long pause
    stage_paused_on: date | None
    reasons: tuple[Reason, ...]  # what holds for the exercises that do not grow


def _summary(
    shared: tuple[Reason, ...], rows: list[ExerciseProgress], limit: int
) -> tuple[Reason, ...]:
    """The facts about all workouts, and the muscle with the fewest sets among the rows."""
    volume = [r for row in rows for r in row.reasons if r.code == ReasonCode.VOLUME]
    least = sorted(volume, key=lambda r: r.value or Decimal(0))[:1]
    order = list(ReasonCode)
    return tuple(sorted([*shared, *least], key=lambda r: order.index(r.code))[:limit])


def _result(point: Point | None) -> Result | None:
    return None if point is None else Result(point.weight, point.reps, point.set_day)


def _run_length(progress: Progress, total: int) -> int:
    """The workouts that count towards the status: only the current run after a pause."""
    return progress.run if progress.status == Status.LOW_DATA and progress.run else total


def _run_first(progress: Progress, done: list[Performance]) -> list[Performance]:
    """The first workout of that run; the very first one when it is not told apart."""
    if progress.status != Status.LOW_DATA or not progress.run or not progress.sessions:
        return done[:1]
    day = progress.sessions[-progress.run].day
    return [p for p in done if p.day == day][:1]


class GetProgress:
    def __init__(
        self,
        exercises: IExerciseRepository,
        log: IWorkoutLogRepository,
        preferences: IPreferencesRepository,
        settings: IExerciseSettingsRepository,
        programs: IProgramRepository,
        config: EngineConfig,
    ) -> None:
        self._exercises = exercises
        self._settings = settings
        self._programs = programs
        self._log = log
        self._preferences = preferences
        self._config = config

    def _best(self, done: list[Performance]) -> Result | None:
        """The strongest working set: by the estimated maximum, else by weight and reps."""
        sets = [
            (estimate_max(fact, self._config) or Decimal(0), fact.weight, fact.reps, p.day)
            for p in done
            for fact in map(map_set_to_fact, p.sets)
            if fact.kind != Kind.WARMUP
        ]
        if not sets:
            return None
        _, weight, reps, day = max(sets)
        return Result(weight, reps, day)

    async def execute(
        self,
        user_id: int,
        today: date,
        scope: Scope,
        workouts: list[WorkoutEntity] | None = None,
    ) -> ProgressOverview:
        """`workouts` limits the history, to see where an exercise stood at some earlier time."""
        first = today - timedelta(days=today.weekday(), weeks=WEEKS - 1)
        if workouts is None:
            workouts = await self._log.list_all(user_id)
        trained = [w.performed_on for w in workouts if any(item.sets for item in w.exercises)]
        starts = [first + timedelta(weeks=n) for n in range(WEEKS)]
        weeks = [
            Week(start, sum(start <= day < start + timedelta(weeks=1) for day in trained))
            for start in starts
        ]

        visible = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        body_weight = (await self._preferences.get_profile(user_id)).body_weight
        program = await active_program(self._programs, user_id)
        stage = Stage(workouts, visible, program, today, self._config)
        since = stage.start if scope == "stage" else None
        coach = await self._preferences.get_coach(user_id)
        rows = []
        for exercise_id in {item.exercise_id for w in workouts for item in w.exercises}:
            exercise = visible.get(exercise_id)
            done = performances(workouts, exercise_id)
            weighted = exercise is not None and exercise.record_type == RecordType.WEIGHTED
            if exercise is None or not weighted or not done or max(p.day for p in done) < first:
                continue
            own = await self._settings.get(user_id, exercise_id)
            weight_type = (own and own.weight_type) or exercise.weight_type
            body = body_of(weight_type, body_weight, self._config)
            progress = progress_of(done, today, self._config, body, since)
            # The sets that stand for the level then and now; with too little data the latest.
            # Over the whole history, what does not grow stands next to the best ever.
            compared = progress.then
            growing = progress.status in (Status.GROWING, Status.SLOW)
            if scope == "all" and compared is not None and not growing:
                compared = max(progress.points, key=lambda point: point.level)
            before, after = (
                (None, self._best(done[-1:]))
                if progress.status == Status.LOW_DATA
                else (_result(compared), _result(progress.now))
            )
            if after is None:  # nothing but warm-ups
                continue
            sessions = tuple(map_performance_to_session(p) for p in done)
            trend = None
            if even_targets_on(coach, own):
                # A newcomer is told of more repetitions from the second workout on.
                fewest = 2 if progress.status == Status.LOW_DATA else 3
                trend = reps_trend(sessions, self._config, fewest)
            row = ExerciseProgress(
                exercise_id,
                exercise.name,
                progress.status,
                progress.since,
                before,
                after,
                workouts=len(progress.points),
                prior=prior_best(sessions, stage.start, body, self._config),
                reasons=()
                if progress.status == Status.GROWING
                else stage.reasons(exercise, done, body),
                level=None if progress.now is None else progress.now.level,
                sessions=_run_length(progress, len(done)),
                first=self._best(_run_first(progress, done)),
                reps_trend=trend,
                shown_status=shown_status(progress.status, trend),
            )
            rows.append((done[-1].day, row))
        rows.sort(key=lambda row: (-row[0].toordinal(), row[1].name, row[1].exercise_id))
        shown = [row for _, row in rows]
        stuck = [r for r in shown if r.shown_status not in (Status.GROWING, Status.LOW_DATA)]
        shared = stage.reasons(
            None, [], regained=all(not r.prior or r.prior.regained for r in stuck)
        )
        summary = _summary(shared, stuck, self._config.reason_limit) if stuck else ()
        return ProgressOverview(weeks, shown, stage.start, stage.paused_on, summary)
