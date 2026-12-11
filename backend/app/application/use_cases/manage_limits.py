"""Places the user said hurt."""

from datetime import date, timedelta

from app.domain.entities.limit import LimitEntity, NewLimitEntity
from app.domain.entities.preferences import Area
from app.domain.exceptions import (
    ExerciseNotFoundError,
    LimitNotFoundError,
    WorkoutNotFoundError,
)
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.limit_repository import ILimitRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.interfaces.workout_repository import IWorkoutRepository


class ManageLimits:
    def __init__(
        self,
        limits: ILimitRepository,
        log: IWorkoutLogRepository,
        locks: IWorkoutRepository,
        exercises: IExerciseRepository,
        uow: IUnitOfWork,
        ask_days: int,
    ) -> None:
        self._limits = limits
        self._log = log
        self._locks = locks
        self._exercises = exercises
        self._uow = uow
        self._ask_after = timedelta(days=ask_days)

    async def active(self, user_id: int) -> tuple[list[LimitEntity], dict[int, str]]:
        """The active limits and the names of exercises."""
        exercises = await self._exercises.search(user_id, "", None, None)
        return await self._limits.list_active(user_id), {e.id: e.name for e in exercises}

    async def report(
        self,
        user_id: int,
        area: Area,
        exercise_id: int | None,
        workout_id: int | None,
        today: date,
    ) -> None:
        # Also serialises a double tap, so one place is not marked twice.
        await self._locks.lock_user(user_id)
        if (
            exercise_id is not None
            and await self._exercises.get_visible(exercise_id, user_id) is None
        ):
            raise ExerciseNotFoundError
        if workout_id is not None:
            workout = await self._log.get(workout_id, user_id)
            if workout is None:
                raise WorkoutNotFoundError
            for item in workout.exercises:
                if item.exercise_id == exercise_id:
                    await self._log.mark_pain(item.id, area)
        ask_on = today + self._ask_after
        same = next(
            (
                limit
                for limit in await self._limits.list_active(user_id)
                if limit.area == area and limit.exercise_id == exercise_id
            ),
            None,
        )
        if same is None:
            await self._limits.create(
                NewLimitEntity(user_id, area, exercise_id, workout_id, today, ask_on)
            )
        else:
            await self._limits.postpone(same.id, ask_on)
        await self._uow.commit()

    async def answer(self, user_id: int, limit_id: int, gone: bool, today: date) -> None:
        await self._locks.lock_user(user_id)
        if all(limit.id != limit_id for limit in await self._limits.list_active(user_id)):
            raise LimitNotFoundError
        if gone:
            await self._limits.end(limit_id, today)
        else:
            await self._limits.postpone(limit_id, today + self._ask_after)
        await self._uow.commit()
