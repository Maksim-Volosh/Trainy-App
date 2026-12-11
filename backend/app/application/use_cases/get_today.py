"""The home screen: the next day of the program with a suggestion per exercise."""

from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from decimal import Decimal
from statistics import median

from app.application.services.workout_view import RestRules, map_settings_to_addons
from app.application.use_cases.finish_workout import FinishWorkout
from app.application.use_cases.suggest_exercise import ExerciseSuggestion, SuggestExercise
from app.domain.entities.exercise import ExerciseEntity, Muscle
from app.domain.entities.plan import PlannedWorkoutEntity
from app.domain.entities.preferences import UserSettingsEntity
from app.domain.entities.program import DayEntity, ProgramEntity, Schedule
from app.domain.entities.workout import WorkoutEntity
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.plan_repository import IPlanRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.journal import (
    felt_easier_last,
    map_performance_to_history,
    muscle_days,
    performances,
    personal_break,
    progress_of,
    unwell_days,
)
from app.domain.services.muscle_volume import MuscleVolume, planned_volume, weekly_volume
from app.domain.services.next_day import next_day
from app.domain.services.schedule import long_pause, missed_workout, planned_workouts
from app.engine.config import EngineConfig
from app.engine.progress import Status
from app.engine.types import BreakReason, Flag, Target
from app.engine.types import WeightType as EngineWeightType

# Time of a set itself, for the length estimate of a day never done yet.
_SET_SECONDS = 45


@dataclass(frozen=True)
class TodayExercise:
    exercise: ExerciseEntity
    suggestion: ExerciseSuggestion
    record_close: bool  # the suggested weight has never been lifted
    plateau: bool


@dataclass(frozen=True)
class TodayDay:
    day: DayEntity
    number: int
    total: int
    minutes: int
    exercises: tuple[TodayExercise, ...]
    ask_break_reason: bool
    can_report: bool  # the break add-on is on


@dataclass(frozen=True)
class Today:
    active: WorkoutEntity | None
    program: ProgramEntity | None
    day: TodayDay | None
    last_workout: date | None
    volume: list[MuscleVolume] | None  # None when the counter is switched off
    planned_volume: dict[Muscle, Decimal]  # by the active program; empty without one
    exercise_names: dict[int, str]
    settings: UserSettingsEntity
    missed: PlannedWorkoutEntity | None
    # A program tied to weekdays has nothing planned for today.
    rest_day: bool
    upcoming: dict[int, PlannedWorkoutEntity]  # by day ID, the next date of each day


class GetToday:
    def __init__(
        self,
        log: IWorkoutLogRepository,
        programs: IProgramRepository,
        exercises: IExerciseRepository,
        exercise_settings: IExerciseSettingsRepository,
        preferences: IPreferencesRepository,
        suggest_exercise: SuggestExercise,
        finish: FinishWorkout,
        rest_rules: RestRules,
        plan: IPlanRepository,
        config: EngineConfig,
    ) -> None:
        self._log = log
        self._programs = programs
        self._exercises = exercises
        self._exercise_settings = exercise_settings
        self._preferences = preferences
        self._suggest_exercise = suggest_exercise
        self._finish = finish
        self._rest_rules = rest_rules
        self._plan = plan
        self._config = config

    async def execute(
        self,
        user_id: int,
        today: date,
        day_id: int | None,
        break_reason: BreakReason | None,
        now: datetime,
    ) -> Today:
        await self._finish.close_stale(user_id, now)
        workouts = await self._log.list_all(user_id)
        exercises = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        settings = await self._preferences.get_settings(user_id)
        profile = await self._preferences.get_profile(user_id)
        program = None
        for summary in await self._programs.list_summaries(user_id):
            if summary.is_active:
                program = await self._programs.get(summary.id, user_id)
        done = [w for w in workouts if not w.is_active]
        day = missed = None
        rest_day = False
        upcoming: dict[int, PlannedWorkoutEntity] = {}
        if program is not None:
            changes = await self._plan.list_all(user_id)
            planned = planned_workouts(program, changes, today, today + timedelta(days=13))
            for item in planned:
                upcoming.setdefault(item.day_id, item)
            rest_day = (
                program.schedule == Schedule.WEEKDAYS
                and bool(planned)
                and all(item.on != today for item in planned)
            )
            missed = missed_workout(program, changes, done, today)
            # The reason given when a workout was moved holds on its new date.
            break_reason = break_reason or next(
                (c.reason for c in changes if c.moved_to == today), None
            )
            chosen = next((d for d in program.days if d.id == day_id), None)
            chosen = chosen or next_day(program, workouts, today, changes)
            if chosen is not None:
                day = await self._day(
                    user_id, program, chosen, done, exercises, settings, today, break_reason
                )
                if missed:
                    # The missed workout has its own question.
                    day = replace(day, ask_break_reason=False)
        return Today(
            active=next((w for w in workouts if w.is_active), None),
            program=program,
            day=day,
            last_workout=done[-1].performed_on if done else None,
            volume=weekly_volume(workouts, exercises, today) if settings.muscle_counter else None,
            planned_volume=(
                planned_volume(program, exercises, profile.days_per_week) if program else {}
            ),
            exercise_names={k: e.name for k, e in exercises.items()},
            settings=settings,
            missed=missed,
            rest_day=rest_day,
            upcoming=upcoming,
        )

    async def _day(
        self,
        user_id: int,
        program: ProgramEntity,
        day: DayEntity,
        workouts: list[WorkoutEntity],
        exercises: dict[int, ExerciseEntity],
        settings: UserSettingsEntity,
        today: date,
        break_reason: BreakReason | None,
    ) -> TodayDay:
        rows = []
        # Only about being away: muscles can wait for weeks while the user keeps training.
        # A program tied to weekdays asks about the missed workout instead.
        ask = (
            settings.breaks
            and program.schedule != Schedule.WEEKDAYS
            and long_pause(sorted({w.performed_on for w in workouts}), today, self._config)
        )
        past = personal_break(workouts, exercises, self._config)
        seconds = 0
        for named in day.exercises:
            plan = named.plan
            exercise = exercises[plan.exercise_id]
            own = await self._exercise_settings.get(user_id, exercise.id)
            done = performances(workouts, exercise.id)
            loaded = muscle_days(workouts, exercises, exercise.primary_muscles)
            suggestion = self._suggest_exercise.execute(
                user_id,
                exercise,
                (own and own.step) or exercise.step,
                [map_performance_to_history(p) for p in reversed(done)],
                loaded,
                today,
                target=Target(
                    plan.scheme, plan.sets, plan.reps_low, plan.reps_high, plan.progression
                ),
                break_reason=break_reason or BreakReason.REST,
                unwell_days=unwell_days(workouts),
                weight_type=EngineWeightType((own and own.weight_type) or exercise.weight_type),
                addons=map_settings_to_addons(settings),
                personal_break=past,
                felt_easier_last=felt_easier_last(workouts, exercise.id),
            )
            weight = suggestion.decision.weight
            best = max((s.values.weight for p in done for s in p.sets), default=None)
            plateau = (
                settings.plateau
                and progress_of(done, loaded, today, self._config).status == Status.PLATEAU
            )
            rows.append(
                TodayExercise(
                    exercise=exercise,
                    suggestion=suggestion,
                    record_close=(
                        weight is not None
                        and best is not None
                        and weight > best
                        and Flag.AFTER_BREAK not in suggestion.decision.flags
                    ),
                    plateau=plateau,
                )
            )
            chosen_rest = (own.rest_seconds if own else None) or plan.rest_seconds
            pause = self._rest_rules.working(chosen_rest, exercise.is_compound, settings)
            seconds += plan.sets * (pause + _SET_SECONDS)
        durations = [
            (w.finished_at - w.started_at).total_seconds()
            for w in workouts
            if w.program_day_id == day.id and w.started_at and w.finished_at
        ][-3:]
        return TodayDay(
            day=day,
            number=next(i for i, d in enumerate(program.days, 1) if d.id == day.id),
            total=len(program.days),
            minutes=round((median(durations) if durations else seconds) / 60),
            exercises=tuple(rows),
            ask_break_reason=ask,
            can_report=settings.breaks,
        )
