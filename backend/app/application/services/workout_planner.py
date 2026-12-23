"""What an exercise added to a workout aims at."""

from app.domain.entities.exercise import ExerciseEntity, RecordType
from app.domain.entities.workout import PlanEntity, WorkoutEntity
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.journal import (
    latest_plan,
    map_performance_to_session,
    performances,
    usual,
)
from app.engine.config import EngineConfig
from app.engine.suggest import default_target


class WorkoutPlanner:
    def __init__(
        self,
        log: IWorkoutLogRepository,
        programs: IProgramRepository,
        exercise_settings: IExerciseSettingsRepository,
        config: EngineConfig,
    ) -> None:
        self._log = log
        self._programs = programs
        self._exercise_settings = exercise_settings
        self._config = config

    async def rest_for(self, user_id: int, exercise_id: int, planned: int | None) -> int | None:
        """The rest chosen last for the exercise wins over the program."""
        own = await self._exercise_settings.get(user_id, exercise_id)
        if own is not None and own.rest_seconds is not None:
            return own.rest_seconds
        return planned

    async def plan(
        self, user_id: int, exercise: ExerciseEntity, workouts: list[WorkoutEntity]
    ) -> PlanEntity:
        """The active program's target, or one read from the history."""
        plans = await self._programs.find_plans(user_id, exercise.id)
        if plans:
            stored = latest_plan(plans, workouts, exercise.id)
            rest = await self.rest_for(user_id, exercise.id, stored.rest_seconds)
            # Without weight the target counts only when the program was given it by hand.
            no_goal = exercise.record_type != RecordType.WEIGHTED and not stored.custom
            return PlanEntity(
                stored.scheme,
                stored.sets,
                0 if no_goal else stored.reps_low,
                0 if no_goal else stored.reps_high,
                rest,
                stored.progression,
            )
        done = usual(performances(workouts, exercise.id))
        sessions = tuple(map_performance_to_session(p) for p in done)
        defaults = await self._programs.get_active_defaults(user_id)
        target = default_target(
            sessions,
            exercise.is_compound,
            None if defaults is None else defaults.scheme,
            self._config,
        )
        rest = await self.rest_for(user_id, exercise.id, None)
        no_goal = exercise.record_type != RecordType.WEIGHTED
        return PlanEntity(
            target.scheme,
            target.sets,
            0 if no_goal else target.reps_low,
            0 if no_goal else target.reps_high,
            rest,
            target.progression,
        )
