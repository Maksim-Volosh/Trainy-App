from app.domain.entities.workout import WarmupMode
from app.domain.exceptions import WorkoutNotFoundError
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository


class SetWarmupMode:
    """The owner's choice of warm-up for an exercise: kept for this workout and for the day of
    the program it came from, so that the next workouts follow it. It can be changed back in
    the exercise's menu of the program editor."""

    def __init__(
        self, log: IWorkoutLogRepository, programs: IProgramRepository, uow: IUnitOfWork
    ) -> None:
        self._log = log
        self._programs = programs
        self._uow = uow

    async def execute(
        self, user_id: int, workout_id: int, workout_exercise_id: int, mode: WarmupMode | None
    ) -> None:
        workout = await self._log.get(workout_id, user_id)
        if workout is None:
            raise WorkoutNotFoundError
        item = next((i for i in workout.exercises if i.id == workout_exercise_id), None)
        if item is None:
            raise WorkoutNotFoundError
        await self._log.set_warmup(item.id, mode)
        # A replacement is only for today: the program keeps what it had.
        if workout.program_day_id is not None and item.replaced_exercise_id is None:
            await self._programs.set_day_warmup(
                user_id, workout.program_day_id, item.exercise_id, mode
            )
        await self._uow.commit()
