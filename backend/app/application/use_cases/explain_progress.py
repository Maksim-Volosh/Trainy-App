from dataclasses import dataclass, replace
from datetime import date

from app.domain.exceptions import ExerciseNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.journal import (
    map_performance_to_session,
    muscle_days,
    performances,
    sessions_since_break,
)
from app.engine.config import EngineConfig
from app.engine.progress import Status
from app.engine.why import Explanation, explain


@dataclass(frozen=True)
class ProgressExplanation:
    explanation: Explanation
    # The last workout before a break the user has not come back from.
    break_since: date | None
    restarted: bool  # earlier workouts are behind a break and are not compared
    plateau_workouts: int
    plateau_days: int
    plateau_growth_percent: int


class ExplainProgress:
    def __init__(
        self,
        exercises: IExerciseRepository,
        settings: IExerciseSettingsRepository,
        preferences: IPreferencesRepository,
        log: IWorkoutLogRepository,
        config: EngineConfig,
    ) -> None:
        self._exercises = exercises
        self._settings = settings
        self._preferences = preferences
        self._log = log
        self._config = config

    async def execute(self, user_id: int, exercise_id: int, today: date) -> ProgressExplanation:
        exercise = await self._exercises.get_visible(exercise_id, user_id)
        if exercise is None:
            raise ExerciseNotFoundError
        settings = await self._settings.get(user_id, exercise_id)
        workouts = await self._log.list_all(user_id)
        visible = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        done = performances(workouts, exercise_id)
        days = muscle_days(workouts, visible, exercise.primary_muscles)
        sessions = sessions_since_break(done, days, today, self._config)
        history = () if sessions is None else sessions
        step = (settings and settings.step) or exercise.step
        explanation = explain(history, step, today, self._config)
        progress = explanation.progress
        show_plateau = (await self._preferences.get_settings(user_id)).plateau
        if progress.status == Status.PLATEAU and not show_plateau:
            explanation = replace(explanation, progress=replace(progress, status=Status.HOLDING))
        return ProgressExplanation(
            explanation,
            map_performance_to_session(done[-1]).day if sessions is None else None,
            restarted=bool(history) and len(history) < len(done),
            plateau_workouts=self._config.plateau_workouts,
            plateau_days=self._config.plateau_days,
            plateau_growth_percent=round(self._config.plateau_growth * 100),
        )
