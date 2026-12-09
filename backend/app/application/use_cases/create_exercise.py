from app.domain.entities.exercise import ExerciseEntity, NewExerciseEntity
from app.domain.exceptions import DuplicateExerciseNameError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork


class CreateExercise:
    def __init__(self, exercises: IExerciseRepository, uow: IUnitOfWork) -> None:
        self._exercises = exercises
        self._uow = uow

    async def execute(self, exercise: NewExerciseEntity) -> ExerciseEntity:
        created = await self._exercises.create_if_absent(exercise)
        if created is None:
            raise DuplicateExerciseNameError
        await self._uow.commit()
        return created
