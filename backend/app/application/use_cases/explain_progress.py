from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.application.use_cases.get_progress import Scope
from app.domain.entities.exercise import RecordType
from app.domain.exceptions import ExerciseNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.even_targets import even_targets_on
from app.domain.services.journal import body_of, map_performance_to_session, performances
from app.domain.services.muscle_volume import HALF, planned_volume
from app.domain.services.stage import Stage, active_program
from app.engine.change import Change, advise_change
from app.engine.config import EngineConfig
from app.engine.progress import Progress, Status, best_set, judge_progress, strength
from app.engine.reasons import Reason
from app.engine.stage import PriorBest, prior_best
from app.engine.trend import RepsDirection, RepsTrend, reps_trend, shown_status


@dataclass(frozen=True)
class DayResult:
    """The best set of one workout: what the chart shows, each day with its own."""

    day: date
    strength: Decimal  # what it makes for a single repetition
    weight: Decimal
    reps: int


@dataclass(frozen=True)
class ProgressExplanation:
    progress: Progress
    last_day: date | None
    change: Change | None  # what to do differently, if the user wants the marks
    stage_start: date | None
    prior: PriorBest | None  # the best set before the stage
    reasons: tuple[Reason, ...]  # only where it is not growing
    trend: tuple[DayResult, ...]
    stage_paused_on: date | None
    reps_trend: RepsTrend | None = None  # only with even targets on
    shown_status: Status | None = None


def _trend(progress: Progress, body: Decimal, config: EngineConfig) -> tuple[DayResult, ...]:
    """Empty while there are too few workouts to draw a line."""
    results = []
    for session in progress.sessions:
        fact = best_set(session, body, config)
        score = None if fact is None else strength(fact, body, config)
        if fact is not None and score is not None:
            results.append(DayResult(session.day, score, fact.weight, fact.reps))
    return tuple(results) if len(results) >= config.trend_min_workouts else ()


class ExplainProgress:
    def __init__(
        self,
        exercises: IExerciseRepository,
        settings: IExerciseSettingsRepository,
        preferences: IPreferencesRepository,
        log: IWorkoutLogRepository,
        programs: IProgramRepository,
        config: EngineConfig,
    ) -> None:
        self._exercises = exercises
        self._settings = settings
        self._preferences = preferences
        self._log = log
        self._programs = programs
        self._config = config

    async def execute(
        self, user_id: int, exercise_id: int, today: date, scope: Scope
    ) -> ProgressExplanation:
        exercise = await self._exercises.get_visible(exercise_id, user_id)
        if exercise is None:
            raise ExerciseNotFoundError
        settings = await self._settings.get(user_id, exercise_id)
        workouts = await self._log.list_all(user_id)
        done = performances(workouts, exercise_id)
        history = tuple(map_performance_to_session(p) for p in done)
        weight_type = (settings and settings.weight_type) or exercise.weight_type
        body_weight = (await self._preferences.get_profile(user_id)).body_weight
        body = body_of(weight_type, body_weight, self._config)
        visible = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        program = await active_program(self._programs, user_id)
        planned = (
            planned_volume(
                program,
                visible,
                (await self._preferences.get_profile(user_id)).days_per_week,
                HALF
                if (await self._preferences.get_coach(user_id)).secondary_muscles
                else Decimal(0),
            )
            if program
            else None
        )
        stage = Stage(workouts, visible, program, today, self._config, planned)
        since = stage.start if scope == "stage" else None
        progress = judge_progress(history, today, self._config, body, since)
        reps = None
        coach = await self._preferences.get_coach(user_id)
        if even_targets_on(coach, settings) and exercise.record_type == RecordType.WEIGHTED:
            reps = reps_trend(history, self._config)
        shown = shown_status(progress.status, reps)
        change = None
        # Where the repetitions grow, nothing is advised to be changed.
        growing_reps = reps is not None and reps.direction == RepsDirection.UP
        if (await self._preferences.get_settings(user_id)).plateau and not growing_reps:
            days = [session.day for session in history]
            change = advise_change(progress.status, progress.since, days, today, self._config)
        return ProgressExplanation(
            progress,
            history[-1].day if history else None,
            change=change,
            stage_start=stage.start,
            prior=prior_best(history, stage.start, body, self._config),
            reasons=()
            if progress.status == Status.GROWING or not done
            else stage.reasons(exercise, done, body),
            trend=_trend(progress, body, self._config),
            stage_paused_on=stage.paused_on,
            reps_trend=reps,
            shown_status=shown,
        )
