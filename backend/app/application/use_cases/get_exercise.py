from app.domain.entities.exercise import ExerciseEntity, ExerciseSettingsEntity
from app.domain.exceptions import ExerciseNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository


class GetExercise:
    def __init__(
        self, exercises: IExerciseRepository, settings: IExerciseSettingsRepository
    ) -> None:
        self._exercises = exercises
        self._settings = settings

    async def execute(
        self, user_id: int, exercise_id: int
    ) -> tuple[ExerciseEntity, ExerciseSettingsEntity | None]:
        exercise = await self._exercises.get_visible(exercise_id, user_id)
        if exercise is None:
            raise ExerciseNotFoundError
        return exercise, await self._settings.get(user_id, exercise_id)
