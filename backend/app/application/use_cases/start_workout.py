from datetime import date, datetime

from app.application.services.workout_planner import WorkoutPlanner
from app.application.services.workout_view import WorkoutViewBuilder
from app.application.use_cases.finish_workout import FinishWorkout
from app.domain.entities.workout import (
    NewWorkoutEntity,
    NewWorkoutExerciseEntity,
    PlanEntity,
    WorkoutSource,
)
from app.domain.exceptions import ProgramNotFoundError
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.suggestion_repository import ISuggestionRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.interfaces.workout_repository import IWorkoutRepository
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
    ) -> None:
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
    ) -> int:
        """Return the workout in progress: a new one, or the one already running."""
        await self._finish.close_stale(user_id, now)
        await self._locks.lock_user(user_id)
        running = await self._log.active(user_id)
        if running is not None:
            return running.id
        day_name = None
        exercises: list[NewWorkoutExerciseEntity] = []
        if day_id is not None:
            day = await self._programs.get_day(day_id, user_id)
            if day is None:
                raise ProgramNotFoundError
            day_name = day.name
            for named in day.exercises:
                plan = named.plan
                rest = await self._planner.rest_for(user_id, plan.exercise_id, plan.rest_seconds)
                exercises.append(
                    NewWorkoutExerciseEntity(
                        plan.exercise_id,
                        PlanEntity(
                            plan.scheme,
                            plan.sets,
                            plan.reps_low,
                            plan.reps_high,
                            rest,
                            plan.progression,
                        ),
                    )
                )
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
            )
        )
        await self._record_suggestions(user_id, workout_id)
        await self._uow.commit()
        return workout_id
