from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.muscle_trend import SHOWN, MuscleTrend, muscle_trends, week_starts


@dataclass(frozen=True)
class MuscleProgress:
    weeks: list[date]  # starts of the shown weeks, the current one last
    muscles: list[MuscleTrend]
    names: dict[int, str]  # of the exercises in the tops


class GetMuscleProgress:
    def __init__(self, exercises: IExerciseRepository, log: IWorkoutLogRepository) -> None:
        self._exercises = exercises
        self._log = log

    async def execute(self, user_id: int, today: date) -> MuscleProgress:
        exercises = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        trends = muscle_trends(await self._log.list_all(user_id), exercises, today)
        names = {
            exercise_id: exercises[exercise_id].name
            for trend in trends
            for exercise_id, _ in trend.top
            if exercise_id in exercises
        }
        return MuscleProgress(week_starts(today)[-SHOWN:], trends, names)


def to_float(value: Decimal | None) -> float | None:
    return None if value is None else float(value)
