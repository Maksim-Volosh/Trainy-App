from app.application.use_cases.exercise_image import forget_images
from app.domain.exceptions import ExerciseInUseError, ExerciseNotFoundError
from app.domain.interfaces.exercise_image_store import IExerciseImageStore
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_repository import IWorkoutRepository


class DeleteExercise:
    def __init__(
        self,
        exercises: IExerciseRepository,
        workouts: IWorkoutRepository,
        programs: IProgramRepository,
        images: IExerciseImageStore,
        uow: IUnitOfWork,
    ) -> None:
        self._exercises = exercises
        self._workouts = workouts
        self._programs = programs
        self._images = images
        self._uow = uow

    async def execute(self, user_id: int, exercise_id: int) -> None:
        exercise = await self._exercises.get_visible(exercise_id, user_id)
        if exercise is None or exercise.owner_id != user_id:
            raise ExerciseNotFoundError
        if exercise_id in await self._workouts.used_exercise_ids(user_id) or (
            await self._programs.uses_exercise(user_id, exercise_id)
        ):
            raise ExerciseInUseError
        await self._exercises.delete(exercise_id)
        await self._uow.commit()
        forget_images(self._images, exercise.images)
