from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.application.services.workout_planner import WorkoutPlanner
from app.application.services.workout_view import map_settings_to_addons
from app.application.use_cases.suggest_exercise import ExerciseSuggestion, SuggestExercise
from app.domain.entities.exercise import ExerciseEntity, ExerciseSettingsEntity, RecordType
from app.domain.entities.workout import HistoryEntry, SetType
from app.domain.exceptions import ExerciseNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.interfaces.workout_repository import IWorkoutRepository
from app.domain.services.even_targets import even_targets_on
from app.domain.services.first_weight import light_start
from app.domain.services.journal import (
    body_of,
    excused_days,
    felt_easier_last,
    map_performance_to_session,
    map_set_to_fact,
    performances,
    personal_break,
    progress_of,
    records_by_set,
    unwell_days,
    usual,
)
from app.domain.services.light_week import is_light, light_floor, light_sets
from app.domain.services.stage import training_days
from app.engine.config import EngineConfig
from app.engine.progress import Progress
from app.engine.records import Record, estimate_max
from app.engine.sets import counted_sets, detect_scheme, working_weight
from app.engine.stage import stage_start
from app.engine.types import Target
from app.engine.types import WeightType as EngineWeightType


@dataclass(frozen=True)
class Best:
    weight: Decimal
    reps: int
    performed_on: date
    estimate: Decimal | None


@dataclass(frozen=True)
class ExerciseCard:
    exercise: ExerciseEntity
    settings: ExerciseSettingsEntity | None
    history: list[HistoryEntry]  # the latest workouts, newest first
    suggestion: ExerciseSuggestion
    progress: Progress
    working_weight: Decimal | None
    best_weight: Best | None
    best_estimate: Best | None
    records: list[list[Record | None]]  # for the sets of `history`


class GetExercise:
    def __init__(
        self,
        exercises: IExerciseRepository,
        settings: IExerciseSettingsRepository,
        workouts: IWorkoutRepository,
        suggest_exercise: SuggestExercise,
        preferences: IPreferencesRepository,
        log: IWorkoutLogRepository,
        config: EngineConfig,
        planner: WorkoutPlanner,
    ) -> None:
        self._planner = planner
        self._preferences = preferences
        self._log = log
        self._config = config
        self._exercises = exercises
        self._settings = settings
        self._workouts = workouts
        self._suggest_exercise = suggest_exercise

    async def execute(self, user_id: int, exercise_id: int, today: date) -> ExerciseCard:
        exercise = await self._exercises.get_visible(exercise_id, user_id)
        if exercise is None:
            raise ExerciseNotFoundError
        settings = await self._settings.get(user_id, exercise_id)
        history = await self._workouts.history(user_id, exercise_id, limit=None)
        days = await self._workouts.days_loading(user_id, exercise.primary_muscles)
        preferences = await self._preferences.get_settings(user_id)
        workouts = await self._log.list_all(user_id)
        plan = await self._planner.plan(user_id, exercise, workouts)
        visible = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        finished = [w for w in workouts if not w.is_active]
        profile = await self._preferences.get_profile(user_id)
        coach = await self._preferences.get_coach(user_id)
        light = light_start(
            exercise,
            (settings and settings.weight_type) or exercise.weight_type,
            coach,
            profile.experience,
            self._config,
        )
        # The same as on the home screen, a light week included.
        easy = is_light(await self._preferences.get_light_week(user_id), today)
        sets = light_sets(plan.sets, self._config) if easy else plan.sets
        suggestion = self._suggest_exercise.execute(
            user_id,
            exercise,
            settings.step if settings else None,
            history,
            days,
            today,
            target=Target(plan.scheme, sets, plan.reps_low, plan.reps_high, plan.progression),
            addons=map_settings_to_addons(preferences),
            personal_break=personal_break(finished, visible, self._config),
            felt_easier_last=felt_easier_last(finished, exercise.id),
            unwell_days=unwell_days(workouts),
            weight_type=EngineWeightType(
                (settings and settings.weight_type) or exercise.weight_type
            ),
            light_start=light,
            range_kept=settings.range_kept if settings else False,
            body=profile.body_weight,
            even_targets=even_targets_on(coach, settings),
            excused_days=excused_days(finished, exercise.id, coach.readiness, self._config),
            light_week=easy,
            light_floor=light_floor(
                exercise, (settings and settings.weight_type) or exercise.weight_type, coach
            ),
        )

        done = performances(workouts, exercise_id)
        weighted = exercise.record_type == RecordType.WEIGHTED
        marks = records_by_set(done, self._config, standing=True) if weighted else {}
        body_weight = profile.body_weight
        weight_type = (settings and settings.weight_type) or exercise.weight_type
        body = body_of(weight_type, body_weight, self._config)
        since = stage_start(training_days(workouts), self._config)
        progress = progress_of(done, today, self._config, body, since)

        lifted = [
            Best(
                s.values.weight,
                s.values.reps,
                p.day,
                estimate_max(map_set_to_fact(s), self._config),
            )
            for p in done
            for s in p.sets
            if weighted and s.values.type in (SetType.WORK, SetType.FAILURE)
        ]
        full = usual(done) or done
        last = map_performance_to_session(full[-1]) if full else None
        return ExerciseCard(
            exercise,
            settings,
            history,
            suggestion,
            progress=progress,
            working_weight=(
                working_weight(last, detect_scheme(last), plan.reps_low, plan.reps_high)
                if weighted and last and counted_sets(last)
                else None
            ),
            best_weight=max(lifted, key=lambda b: (b.weight, b.reps), default=None),
            best_estimate=max(
                (b for b in lifted if b.estimate is not None),
                key=lambda b: b.estimate or 0,
                default=None,
            ),
            records=[[marks.get(s.id) for s in p.sets] for p in reversed(done)],
        )
