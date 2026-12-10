from datetime import datetime

from app.application.services.workout_view import WorkoutView, WorkoutViewBuilder
from app.application.use_cases.finish_workout import FinishWorkout
from app.domain.exceptions import WorkoutNotFoundError
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository


class ReadWorkout:
    def __init__(
        self, log: IWorkoutLogRepository, views: WorkoutViewBuilder, finish: FinishWorkout
    ) -> None:
        self._log = log
        self._views = views
        self._finish = finish

    async def current(self, user_id: int, now: datetime) -> WorkoutView | None:
        await self._finish.close_stale(user_id, now)
        workout = await self._log.active(user_id)
        if workout is None:
            return None
        return await self.one(user_id, workout.id)

    async def one(self, user_id: int, workout_id: int) -> WorkoutView:
        workouts = await self._log.list_all(user_id)
        workout = next((w for w in workouts if w.id == workout_id), None)
        if workout is None:
            raise WorkoutNotFoundError
        return await self._views.build(user_id, workout, workouts)
