from app.domain.exceptions import ExerciseNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork


class DeleteExercise:
    def __init__(self, exercises: IExerciseRepository, uow: IUnitOfWork) -> None:
        self._exercises = exercises
        self._uow = uow

    async def execute(self, user_id: int, exercise_id: int) -> None:
        exercise = await self._exercises.get_visible(exercise_id, user_id)
        if exercise is None or exercise.owner_id != user_id:
            raise ExerciseNotFoundError
        await self._exercises.delete(exercise_id)
        await self._uow.commit()
