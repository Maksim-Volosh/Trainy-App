from app.domain.entities.exercise import ExerciseEntity, ExerciseSettingsEntity
from app.domain.entities.workout import HistoryEntry
from app.domain.exceptions import ExerciseNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.workout_repository import IWorkoutRepository


class GetExercise:
    def __init__(
        self,
        exercises: IExerciseRepository,
        settings: IExerciseSettingsRepository,
        workouts: IWorkoutRepository,
        history_limit: int,
    ) -> None:
        self._exercises = exercises
        self._settings = settings
        self._workouts = workouts
        self._history_limit = history_limit

    async def execute(
        self, user_id: int, exercise_id: int
    ) -> tuple[ExerciseEntity, ExerciseSettingsEntity | None, list[HistoryEntry]]:
        exercise = await self._exercises.get_visible(exercise_id, user_id)
        if exercise is None:
            raise ExerciseNotFoundError
        return (
            exercise,
            await self._settings.get(user_id, exercise_id),
            await self._workouts.history(user_id, exercise_id, self._history_limit),
        )
