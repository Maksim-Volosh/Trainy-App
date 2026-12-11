from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from app.application.use_cases.get_progress import Scope
from app.domain.exceptions import ExerciseNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.journal import body_of, map_performance_to_session, performances
from app.domain.services.stage import Stage, active_program
from app.engine.config import EngineConfig
from app.engine.progress import Point, Progress, Status
from app.engine.reasons import Reason
from app.engine.stage import PriorBest, prior_best
from app.engine.why import Explanation, explain


@dataclass(frozen=True)
class Trend:
    points: tuple[Point, ...]  # the level at each workout, oldest first
    change_percent: int | None  # today's level against the compared one
    since: date | None  # the day of the compared one


@dataclass(frozen=True)
class ProgressExplanation:
    explanation: Explanation
    last_day: date | None
    actions: bool  # offer what to try: stuck or going down, and the user wants the marks
    stage_start: date | None
    prior: PriorBest | None  # the best set before the stage
    reasons: tuple[Reason, ...]  # only where it is not growing
    peak: Point | None  # the best level ever, over the whole history
    trend: Trend | None
    stage_paused_on: date | None


def _trend(progress: Progress, config: EngineConfig) -> Trend | None:
    """The level the status is judged by, from what it is compared with: never at odds."""
    points, then = progress.points, progress.then
    if len(points) < config.trend_min_workouts:
        return None
    start = points[-1].day - timedelta(days=config.growth_days)
    if then is not None:
        start = min(start, then.day)
    shown = tuple(p for p in points if p.day >= start)
    change = None
    if then is not None:
        percent = (points[-1].level / then.level - 1) * 100
        change = int(percent.quantize(Decimal(1), rounding=ROUND_HALF_UP))
    return Trend(shown, change, then.day if then else None)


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
        step = (settings and settings.step) or exercise.step
        weight_type = (settings and settings.weight_type) or exercise.weight_type
        body_weight = (await self._preferences.get_profile(user_id)).body_weight
        body = body_of(weight_type, body_weight, self._config)
        visible = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        program = await active_program(self._programs, user_id)
        stage = Stage(workouts, visible, program, today, self._config)
        since = stage.start if scope == "stage" else None
        explanation = explain(history, step, today, self._config, body, since)
        progress = explanation.progress
        peak = None
        if scope == "all" and progress.then is not None:
            peak = max(progress.points, key=lambda point: point.level)
        stuck = explanation.progress.status in (Status.DECLINE, Status.PLATEAU)
        return ProgressExplanation(
            explanation,
            history[-1].day if history else None,
            actions=stuck and (await self._preferences.get_settings(user_id)).plateau,
            stage_start=stage.start,
            prior=prior_best(history, stage.start, body, self._config),
            reasons=()
            if progress.status == Status.GROWING or not done
            else stage.reasons(exercise, done, body),
            peak=peak,
            trend=_trend(progress, self._config),
            stage_paused_on=stage.paused_on,
        )
