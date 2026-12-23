from dataclasses import replace

from app.application.services.workout_planner import WorkoutPlanner
from app.domain.entities.exercise import ExerciseEntity, alike_record
from app.domain.entities.workout import (
    Hardship,
    NewWorkoutExerciseEntity,
    PlanEntity,
    RemovedExerciseEntity,
    ReplaceReason,
    TrimEntity,
    WorkoutDetails,
    WorkoutEntity,
    WorkoutExerciseEntity,
    WorkoutSource,
)
from app.domain.exceptions import ExerciseNotFoundError, WorkoutNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.limit_repository import ILimitRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.rest_message_repository import IRestMessageRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.interfaces.workout_repository import IWorkoutRepository
from app.domain.services.areas import order_replacements
from app.domain.services.journal import map_set_to_fact
from app.domain.services.light_week import light_sets, light_warmup
from app.engine.config import EngineConfig
from app.engine.sets import counted

_REPLACEMENTS = 5


def find_item(workout: WorkoutEntity, workout_exercise_id: int) -> WorkoutExerciseEntity:
    for item in workout.exercises:
        if item.id == workout_exercise_id:
            return item
    raise WorkoutNotFoundError


class ChangeWorkout:
    """Edits of a workout other than its sets."""

    def __init__(
        self,
        log: IWorkoutLogRepository,
        locks: IWorkoutRepository,
        exercises: IExerciseRepository,
        messages: IRestMessageRepository,
        planner: WorkoutPlanner,
        uow: IUnitOfWork,
        limits: ILimitRepository,
        preferences: IPreferencesRepository,
        config: EngineConfig,
    ) -> None:
        self._config = config
        self._limits = limits
        self._preferences = preferences
        self._log = log
        self._locks = locks
        self._exercises = exercises
        self._messages = messages
        self._planner = planner
        self._uow = uow

    async def _workout(self, user_id: int, workout_id: int) -> WorkoutEntity:
        await self._locks.lock_user(user_id)
        workout = await self._log.get(workout_id, user_id)
        if workout is None:
            raise WorkoutNotFoundError
        return workout

    async def _exercise(self, user_id: int, exercise_id: int) -> ExerciseEntity:
        exercise = await self._exercises.get_visible(exercise_id, user_id)
        if exercise is None:
            raise ExerciseNotFoundError
        return exercise

    async def _plan(
        self, user_id: int, workout: WorkoutEntity, exercise: ExerciseEntity
    ) -> PlanEntity:
        plan = await self._planner.plan(user_id, exercise, await self._log.list_all(user_id))
        if not workout.light_week:
            return plan
        return replace(
            plan,
            sets=light_sets(plan.sets, self._config),
            warmup=light_warmup(plan.warmup),
        )

    async def add_exercise(self, user_id: int, workout_id: int, exercise_id: int) -> None:
        workout = await self._workout(user_id, workout_id)
        exercise = await self._exercise(user_id, exercise_id)
        # A second tap on the same exercise must not add it twice.
        if any(item.exercise_id == exercise_id for item in workout.exercises):
            return
        plan = await self._plan(user_id, workout, exercise)
        await self._log.add_exercise(
            workout.id, NewWorkoutExerciseEntity(exercise.id, plan), len(workout.exercises)
        )
        await self._uow.commit()

    async def replace_exercise(
        self,
        user_id: int,
        workout_id: int,
        workout_exercise_id: int,
        exercise_id: int,
        reason: ReplaceReason,
    ) -> None:
        workout = await self._workout(user_id, workout_id)
        item = find_item(workout, workout_exercise_id)
        exercise = await self._exercise(user_id, exercise_id)
        if any(other.exercise_id == exercise_id for other in workout.exercises):
            return
        plan = await self._plan(user_id, workout, exercise)
        # The replacement takes the place in the pair too.
        new = NewWorkoutExerciseEntity(
            exercise.id, plan, item.exercise_id, reason, item.superset_group
        )
        if item.sets:
            await self._log.set_superset([item.id], None)
            # What was done stays; the replacement goes right after it.
            position = workout.exercises.index(item) + 1
            await self._log.add_exercise(workout.id, new, position)
        else:
            await self._log.replace_exercise(item.id, new)
        await self._uow.commit()

    async def set_superset(
        self, user_id: int, workout_id: int, workout_exercise_id: int, with_next: bool
    ) -> None:
        """Pair the exercise with the next one, or split the pair it is in."""
        workout = await self._workout(user_id, workout_id)
        item = find_item(workout, workout_exercise_id)
        position = workout.exercises.index(item)
        pair = [item, *workout.exercises[position + 1 : position + 2]] if with_next else [item]
        if with_next and len(pair) < 2:
            return
        groups = {i.superset_group for i in pair} - {None}
        split = [i.id for i in workout.exercises if i in pair or i.superset_group in groups]
        await self._log.set_superset(split, None)
        if with_next:
            used = [i.superset_group or 0 for i in workout.exercises]
            await self._log.set_superset([i.id for i in pair], max(used) + 1)
        await self._uow.commit()

    async def restore_exercise(self, user_id: int, workout_id: int, exercise_id: int) -> None:
        """Bring back an exercise left out for lack of time, at the end."""
        workout = await self._workout(user_id, workout_id)
        trim = workout.trim
        removed = trim.removed if trim else ()
        found = next((r for r in removed if r.exercise_id == exercise_id), None)
        # A second tap finds nothing to bring back.
        if trim is None or found is None:
            return
        if all(item.exercise_id != exercise_id for item in workout.exercises):
            await self._log.add_exercise(
                workout.id,
                NewWorkoutExerciseEntity(exercise_id, found.plan),
                len(workout.exercises),
            )
        left = tuple(r for r in trim.removed if r is not found)
        await self._log.save_trim(workout.id, replace(trim, removed=left))
        await self._uow.commit()

    async def ease_exercise(
        self,
        user_id: int,
        workout_id: int,
        workout_exercise_id: int,
        reason: Hardship,
        sets: int | None,
    ) -> None:
        """Remember why today is hard; fewer sets when the time is short.

        The lighter weight is picked on the screen and logged with the sets.
        """
        workout = await self._workout(user_id, workout_id)
        item = find_item(workout, workout_exercise_id)
        await self._log.set_hardship(item.id, reason)
        if sets is not None and item.plan is not None:
            done = len(counted(tuple(map_set_to_fact(s) for s in item.sets)))
            await self._log.set_planned_sets(item.id, max(sets, done, 1))
        await self._uow.commit()

    async def remove_exercise(
        self,
        user_id: int,
        workout_id: int,
        workout_exercise_id: int,
        reason: Hardship | None = None,
    ) -> None:
        workout = await self._workout(user_id, workout_id)
        item = find_item(workout, workout_exercise_id)
        named = reason is not None or workout.source == WorkoutSource.PROGRAM
        # A warm-up alone is still a skip: the exercise itself was not done.
        done = counted(tuple(map_set_to_fact(s) for s in item.sets))
        if named and item.plan is not None and not done:
            # Kept in the trim, so it can be brought back and the summary names it.
            trim = workout.trim or TrimEntity(False, ())
            left = (*trim.removed, RemovedExerciseEntity(item.exercise_id, item.plan, reason))
            await self._log.save_trim(workout.id, replace(trim, removed=left))
        await self._log.remove_exercise(item.id)
        if workout.rest and workout.rest.workout_exercise_id == item.id:
            await self._log.set_rest(workout.id, None)
            await self._messages.clear(user_id)
        await self._uow.commit()

    async def name_removed(
        self, user_id: int, workout_id: int, exercise_id: int, reason: Hardship
    ) -> None:
        """The reason of an exercise that was skipped, told afterwards."""
        workout = await self._workout(user_id, workout_id)
        trim = workout.trim
        if trim is None or all(r.exercise_id != exercise_id for r in trim.removed):
            return
        named = tuple(
            replace(r, reason=reason) if r.exercise_id == exercise_id else r for r in trim.removed
        )
        await self._log.save_trim(workout.id, replace(trim, removed=named))
        await self._uow.commit()

    async def stop_exercise(
        self,
        user_id: int,
        workout_id: int,
        workout_exercise_id: int,
        reason: Hardship | None = None,
    ) -> None:
        """No more sets of it today; the recorded ones stay, and so does the reason."""
        workout = await self._workout(user_id, workout_id)
        item = find_item(workout, workout_exercise_id)
        done = len(counted(tuple(map_set_to_fact(s) for s in item.sets)))
        if not done:
            await self.remove_exercise(user_id, workout_id, workout_exercise_id, reason)
            return
        if reason is not None:
            await self._log.set_hardship(item.id, reason)
        await self._log.set_planned_sets(item.id, done)
        await self._uow.commit()

    async def reorder(self, user_id: int, workout_id: int, ids: list[int]) -> None:
        workout = await self._workout(user_id, workout_id)
        # IDs of other workouts are ignored; missing ones keep their order at the end.
        known = [item.id for item in workout.exercises]
        ordered = [i for i in dict.fromkeys(ids) if i in known]
        ordered += [i for i in known if i not in ordered]
        await self._log.reorder(workout.id, ordered)
        await self._uow.commit()

    async def save_details(self, user_id: int, workout_id: int, details: WorkoutDetails) -> None:
        workout = await self._workout(user_id, workout_id)
        await self._log.save_details(workout.id, details)
        await self._uow.commit()

    async def delete(self, user_id: int, workout_id: int) -> None:
        workout = await self._workout(user_id, workout_id)
        await self._log.delete(workout.id)
        if workout.is_active:
            await self._messages.clear(user_id)
        await self._uow.commit()

    async def replacements(
        self, user_id: int, workout_id: int, workout_exercise_id: int, equipment: str | None = None
    ) -> list[tuple[ExerciseEntity, bool]]:
        """Up to five alike exercises: done before first, then the same equipment.

        With `equipment` only the exercises on that equipment are offered (dumbbells for a bar
        that is too heavy).

        For a sore area the ones loading it less come first.
        """
        workout = await self._log.get(workout_id, user_id)
        if workout is None:
            raise WorkoutNotFoundError
        item = find_item(workout, workout_exercise_id)
        current = await self._exercise(user_id, item.exercise_id)
        taken = {other.exercise_id for other in workout.exercises}
        done = await self._locks.used_exercise_ids(user_id)
        muscles = set(current.primary_muscles)
        candidates = [
            e
            for e in await self._exercises.search(user_id, "", None, None)
            if e.id not in taken
            and alike_record(current, e)
            and muscles & {*e.primary_muscles, *e.secondary_muscles}
            and (equipment is None or e.equipment == equipment)
        ]
        coach = await self._preferences.get_coach(user_id)
        found = order_replacements(
            current,
            candidates,
            done,
            coach.cautions,
            coach.excluded,
            await self._limits.list_active(user_id),
            _REPLACEMENTS,
        )
        return [(e, e.id in done) for e in found]
