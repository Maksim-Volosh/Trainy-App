from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.muscle_trend import SHOWN, MuscleTrend, muscle_trends, week_starts
from app.domain.services.muscle_volume import HALF


@dataclass(frozen=True)
class MuscleProgress:
    weeks: list[date]  # starts of the shown weeks, the current one last
    muscles: list[MuscleTrend]
    names: dict[int, str]  # of the exercises in the tops


class GetMuscleProgress:
    def __init__(
        self,
        exercises: IExerciseRepository,
        log: IWorkoutLogRepository,
        preferences: IPreferencesRepository,
    ) -> None:
        self._exercises = exercises
        self._log = log
        self._preferences = preferences

    async def execute(self, user_id: int, today: date) -> MuscleProgress:
        exercises = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        coach = await self._preferences.get_coach(user_id)
        secondary = HALF if coach.secondary_muscles else Decimal(0)
        trends = muscle_trends(await self._log.list_all(user_id), exercises, today, secondary)
        names = {
            exercise_id: exercises[exercise_id].name
            for trend in trends
            for exercise_id, _ in trend.top
            if exercise_id in exercises
        }
        return MuscleProgress(week_starts(today)[-SHOWN:], trends, names)


def to_float(value: Decimal | None) -> float | None:
    return None if value is None else float(value)
