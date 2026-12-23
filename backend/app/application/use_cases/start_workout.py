from dataclasses import replace
from datetime import date, datetime

from app.application.services.workout_planner import WorkoutPlanner
from app.application.services.workout_view import WorkoutViewBuilder
from app.application.use_cases.finish_workout import FinishWorkout
from app.application.use_cases.get_today import GetToday
from app.domain.entities.exercise import RecordType
from app.domain.entities.workout import (
    Hardship,
    NewWorkoutEntity,
    NewWorkoutExerciseEntity,
    PlanEntity,
    RemovedExerciseEntity,
    TrimEntity,
    WorkoutSource,
)
from app.domain.exceptions import ProgramNotFoundError
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.suggestion_repository import ISuggestionRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.interfaces.workout_repository import IWorkoutRepository
from app.domain.services.light_week import is_light, light_sets, light_warmup
from app.engine.config import EngineConfig
from app.engine.types import BreakReason


class StartWorkout:
    def __init__(
        self,
        log: IWorkoutLogRepository,
        locks: IWorkoutRepository,
        programs: IProgramRepository,
        planner: WorkoutPlanner,
        finish: FinishWorkout,
        journal: ISuggestionRepository,
        views: WorkoutViewBuilder,
        uow: IUnitOfWork,
        today: GetToday,
        preferences: IPreferencesRepository,
        config: EngineConfig,
    ) -> None:
        self._preferences = preferences
        self._config = config
        self._today = today
        self._journal = journal
        self._views = views
        self._log = log
        self._locks = locks
        self._programs = programs
        self._planner = planner
        self._finish = finish
        self._uow = uow

    async def _record_suggestions(self, user_id: int, workout_id: int) -> None:
        """What the user is shown at the start goes to the journal."""
        workouts = await self._log.list_all(user_id)
        workout = next(w for w in workouts if w.id == workout_id)
        view = await self._views.build(user_id, workout, workouts)
        for exercise in view.exercises:
            if exercise.suggestion is not None and exercise.suggestion.entry is not None:
                await self._journal.add_if_new(exercise.suggestion.entry)

    async def execute(
        self,
        user_id: int,
        day_id: int | None,
        today: date,
        break_reason: BreakReason | None,
        now: datetime,
        minutes: int | None = None,
    ) -> int:
        """Return the workout in progress: a new one, or the one already running."""
        await self._finish.close_stale(user_id, now)
        await self._locks.lock_user(user_id)
        running = await self._log.active(user_id)
        if running is not None:
            return running.id
        light = is_light(await self._preferences.get_light_week(user_id), today)
        day_name = None
        cut = None
        if day_id is not None and minutes is not None:
            seen = await self._today.execute(user_id, today, day_id, break_reason, now, minutes)
            if seen.day is not None and seen.day.day.id == day_id:
                cut = seen.day.cut
        removed: list[RemovedExerciseEntity] = []
        exercises: list[NewWorkoutExerciseEntity] = []
        groups: dict[int, int] = {}
        if day_id is not None:
            day = await self._programs.get_day(day_id, user_id)
            if day is None:
                raise ProgramNotFoundError
            day_name = day.name
            used = max((n.plan.superset_group or 0 for n in day.exercises), default=0)
            for number, pair in enumerate(cut.pairs if cut else (), used + 1):
                groups.update(dict.fromkeys(pair, number))
            for position, named in enumerate(day.exercises):
                plan = named.plan
                rest = await self._planner.rest_for(user_id, plan.exercise_id, plan.rest_seconds)
                no_goal = named.record_type != RecordType.WEIGHTED and not plan.custom
                target = PlanEntity(
                    plan.scheme,
                    plan.sets,
                    0 if no_goal else plan.reps_low,
                    0 if no_goal else plan.reps_high,
                    rest,
                    plan.progression,
                    plan.warmup,
                )
                if light:
                    target = replace(
                        target,
                        sets=light_sets(target.sets, self._config),
                        warmup=light_warmup(target.warmup),
                    )
                if cut and position in cut.removed:
                    removed.append(
                        RemovedExerciseEntity(plan.exercise_id, target, Hardship.TIME_BUDGET)
                    )
                    continue
                if cut and position in cut.sets:
                    target = replace(target, sets=cut.sets[position][1])
                if cut and position in cut.rest:
                    target = replace(target, rest_seconds=cut.rest[position][1])
                group = groups.get(position, plan.superset_group)
                exercises.append(
                    NewWorkoutExerciseEntity(plan.exercise_id, target, superset_group=group)
                )
        trim = None
        if cut and (removed or cut.short_warmup or cut.sets or cut.rest or cut.pairs):
            trim = TrimEntity(cut.short_warmup, tuple(removed))
        workout_id = await self._log.create(
            NewWorkoutEntity(
                user_id=user_id,
                performed_on=today,
                source=WorkoutSource.EMPTY if day_id is None else WorkoutSource.PROGRAM,
                started_at=now,
                program_day_id=day_id,
                day_name=day_name,
                break_reason=break_reason,
                exercises=tuple(exercises),
                time_budget=None if cut is None else cut.budget,
                trim=trim,
                light_week=light,
            )
        )
        await self._record_suggestions(user_id, workout_id)
        await self._uow.commit()
        return workout_id
