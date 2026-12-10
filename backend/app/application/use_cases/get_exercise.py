from dataclasses import dataclass
from datetime import date

from app.application.services.workout_view import map_settings_to_addons
from app.application.use_cases.suggest_exercise import ExerciseSuggestion, SuggestExercise
from app.domain.entities.exercise import ExerciseEntity, ExerciseSettingsEntity
from app.domain.entities.workout import HistoryEntry
from app.domain.exceptions import ExerciseNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.workout_repository import IWorkoutRepository


@dataclass(frozen=True)
class ExerciseCard:
    exercise: ExerciseEntity
    settings: ExerciseSettingsEntity | None
    history: list[HistoryEntry]  # the latest workouts, newest first
    suggestion: ExerciseSuggestion


class GetExercise:
    def __init__(
        self,
        exercises: IExerciseRepository,
        settings: IExerciseSettingsRepository,
        workouts: IWorkoutRepository,
        suggest_exercise: SuggestExercise,
        preferences: IPreferencesRepository,
        history_limit: int,
    ) -> None:
        self._preferences = preferences
        self._exercises = exercises
        self._settings = settings
        self._workouts = workouts
        self._suggest_exercise = suggest_exercise
        self._history_limit = history_limit

    async def execute(self, user_id: int, exercise_id: int, today: date) -> ExerciseCard:
        exercise = await self._exercises.get_visible(exercise_id, user_id)
        if exercise is None:
            raise ExerciseNotFoundError
        settings = await self._settings.get(user_id, exercise_id)
        history = await self._workouts.history(user_id, exercise_id, limit=None)
        step = (settings and settings.step) or exercise.step
        muscle_days = await self._workouts.days_loading(user_id, exercise.primary_muscles)
        preferences = await self._preferences.get_settings(user_id)
        suggestion = await self._suggest_exercise.execute(
            user_id,
            exercise,
            step,
            history,
            muscle_days,
            today,
            addons=map_settings_to_addons(preferences),
        )
        return ExerciseCard(exercise, settings, history[: self._history_limit], suggestion)
