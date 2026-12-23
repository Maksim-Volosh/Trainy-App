from dataclasses import replace

from app.application.use_cases.suggest_exercise import map_history_to_sessions
from app.domain.entities.exercise import WeightType
from app.domain.exceptions import ExerciseNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.workout_repository import IWorkoutRepository
from app.domain.services.even_targets import even_targets_on
from app.domain.services.exercise_graph import GraphPoint, graph_points
from app.engine.config import EngineConfig
from app.engine.trend import reps_wins


class GetExerciseGraph:
    def __init__(
        self,
        exercises: IExerciseRepository,
        settings: IExerciseSettingsRepository,
        workouts: IWorkoutRepository,
        preferences: IPreferencesRepository,
        config: EngineConfig,
    ) -> None:
        self._exercises = exercises
        self._settings = settings
        self._workouts = workouts
        self._preferences = preferences
        self._config = config

    async def execute(self, user_id: int, exercise_id: int) -> list[GraphPoint]:
        exercise = await self._exercises.get_visible(exercise_id, user_id)
        if exercise is None:
            raise ExerciseNotFoundError
        settings = await self._settings.get(user_id, exercise_id)
        weight_type = (settings and settings.weight_type) or exercise.weight_type
        history = await self._workouts.history(user_id, exercise_id, limit=None)
        points = graph_points(history, weight_type == WeightType.PER_DUMBBELL, self._config)
        coach = await self._preferences.get_coach(user_id)
        if not even_targets_on(coach, settings):
            return points
        wins = reps_wins(map_history_to_sessions(history), self._config)
        return [replace(point, win=wins.get(point.day)) for point in points]
