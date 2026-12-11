from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.journal import (
    Performance,
    map_set_to_fact,
    muscle_days,
    performances,
    progress_of,
)
from app.engine.config import EngineConfig
from app.engine.progress import Evidence, Status
from app.engine.records import estimate_max
from app.engine.types import Kind

# The screen always looks this far back, the current week included.
WEEKS = 8


@dataclass(frozen=True)
class Result:
    weight: Decimal
    reps: int
    performed_on: date
    # Further sets at the same weight, where they are part of the comparison.
    more_reps: tuple[int, ...] = ()


@dataclass(frozen=True)
class ExerciseProgress:
    exercise_id: int
    name: str
    status: Status
    before: Result | None  # None while there is nothing to compare with
    after: Result


@dataclass(frozen=True)
class Week:
    start: date
    workouts: int


@dataclass(frozen=True)
class ProgressOverview:
    weeks: list[Week]  # oldest first
    exercises: list[ExerciseProgress]  # the latest done first


def _result(evidence: Evidence | None) -> Result | None:
    if evidence is None:
        return None
    reps, *more = evidence.reps
    return Result(evidence.weight, reps, evidence.day, tuple(more))


class GetProgress:
    def __init__(
        self,
        exercises: IExerciseRepository,
        log: IWorkoutLogRepository,
        preferences: IPreferencesRepository,
        config: EngineConfig,
    ) -> None:
        self._exercises = exercises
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

    async def execute(self, user_id: int, today: date) -> ProgressOverview:
        first = today - timedelta(days=today.weekday(), weeks=WEEKS - 1)
        workouts = await self._log.list_all(user_id)
        trained = [w.performed_on for w in workouts if any(item.sets for item in w.exercises)]
        starts = [first + timedelta(weeks=n) for n in range(WEEKS)]
        weeks = [
            Week(start, sum(start <= day < start + timedelta(weeks=1) for day in trained))
            for start in starts
        ]

        visible = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        show_plateau = (await self._preferences.get_settings(user_id)).plateau
        rows = []
        for exercise_id in {item.exercise_id for w in workouts for item in w.exercises}:
            exercise = visible.get(exercise_id)
            done = performances(workouts, exercise_id)
            if exercise is None or not done or max(p.day for p in done) < first:
                continue
            days = muscle_days(workouts, visible, exercise.primary_muscles)
            progress = progress_of(done, days, today, self._config)
            status = progress.status
            if status == Status.PLATEAU and not show_plateau:
                status = Status.HOLDING
            # The sets the status was decided by; with too little data only the latest one.
            before, after = (
                (None, self._best(done[-1:]))
                if status == Status.LOW_DATA
                else (_result(progress.before), _result(progress.after))
            )
            if after is None:  # nothing but warm-ups
                continue
            rows.append(
                (done[-1].day, ExerciseProgress(exercise_id, exercise.name, status, before, after))
            )
        rows.sort(key=lambda row: (-row[0].toordinal(), row[1].name, row[1].exercise_id))
        return ProgressOverview(weeks, [row for _, row in rows])
