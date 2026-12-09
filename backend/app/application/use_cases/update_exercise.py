from dataclasses import asdict, replace

from app.domain.entities.exercise import NewExerciseEntity
from app.domain.exceptions import DuplicateExerciseNameError, ExerciseNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork


class UpdateExercise:
    def __init__(self, exercises: IExerciseRepository, uow: IUnitOfWork) -> None:
        self._exercises = exercises
        self._uow = uow

    async def execute(self, exercise_id: int, changes: NewExerciseEntity) -> None:
        exercise = await self._exercises.get_visible(exercise_id, changes.owner_id)
        if exercise is None or exercise.owner_id != changes.owner_id:
            raise ExerciseNotFoundError
        if not await self._exercises.update(replace(exercise, **asdict(changes))):
            raise DuplicateExerciseNameError
        await self._uow.commit()
