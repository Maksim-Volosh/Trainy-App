from dataclasses import replace
from datetime import datetime, timedelta

from app.application.services.workout_view import RestRules
from app.application.use_cases.change_workout import find_item
from app.domain.entities.workout import (
    RestEntity,
    SetType,
    SetValues,
    WorkoutEntity,
    WorkoutExerciseEntity,
)
from app.domain.exceptions import ExerciseNotFoundError, WorkoutNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.rest_message_repository import IRestMessageRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.interfaces.workout_repository import IWorkoutRepository
from app.domain.services.first_weight import helps_with_first_weight
from app.domain.services.journal import map_set_to_fact, performances
from app.domain.services.last_set_rest import extra_seconds
from app.domain.services.supersets import partner_of
from app.engine.config import EngineConfig
from app.engine.probe import probe
from app.engine.sets import counted
from app.engine.types import Target


def _normalized(values: SetValues) -> SetValues:
    # A set to failure has nothing left by definition.
    if values.type == SetType.FAILURE:
        return replace(values, reps_in_reserve=0)
    return values


class LogSets:
    def __init__(
        self,
        log: IWorkoutLogRepository,
        locks: IWorkoutRepository,
        exercises: IExerciseRepository,
        preferences: IPreferencesRepository,
        messages: IRestMessageRepository,
        rest_rules: RestRules,
        uow: IUnitOfWork,
        config: EngineConfig,
        exercise_settings: IExerciseSettingsRepository,
    ) -> None:
        self._config = config
        self._exercise_settings = exercise_settings
        self._log = log
        self._locks = locks
        self._exercises = exercises
        self._preferences = preferences
        self._messages = messages
        self._rest_rules = rest_rules
        self._uow = uow

    async def _workout(self, user_id: int, workout_id: int) -> WorkoutEntity:
        await self._locks.lock_user(user_id)
        workout = await self._log.get(workout_id, user_id)
        if workout is None:
            raise WorkoutNotFoundError
        return workout

    async def _settle_warmups(
        self, user_id: int, workout_id: int, workout_exercise_id: int
    ) -> None:
        """Once the working weight is found, the lighter sets before it were a warm-up."""
        workouts = await self._log.list_all(user_id)
        index = next(i for i, w in enumerate(workouts) if w.id == workout_id)
        item: WorkoutExerciseEntity = find_item(workouts[index], workout_exercise_id)
        plan = item.plan
        if plan is None or not workouts[index].is_active:
            return
        for earlier in performances(workouts[:index], item.exercise_id):
            if counted(tuple(map_set_to_fact(s) for s in earlier.sets)):
                return
        coach = await self._preferences.get_coach(user_id)
        profile = await self._preferences.get_profile(user_id)
        if not helps_with_first_weight(coach, profile.experience):
            return
        exercise = await self._exercises.get_visible(item.exercise_id, user_id)
        if exercise is None:
            raise ExerciseNotFoundError
        target = Target(plan.scheme, plan.sets, plan.reps_low, plan.reps_high, plan.progression)
        sets = tuple(map_set_to_fact(s) for s in item.sets)
        # A new exercise has no history yet: only the user's own step can differ.
        own = await self._exercise_settings.get(user_id, exercise.id)
        step = (own and own.step) or exercise.step
        found = probe(sets, target, step, exercise.is_compound, self._config)
        for position in found.lighter:
            logged = item.sets[position]
            if logged.values.type != SetType.WARMUP:
                await self._log.update_set(logged.id, replace(logged.values, type=SetType.WARMUP))

    async def _pair_rest(
        self, user_id: int, workout: WorkoutEntity, item_id: int, usual: int
    ) -> int:
        """The rest after a working set; in a pair it comes once both have done a set."""
        item = find_item(workout, item_id)
        partner = partner_of(workout.exercises, item)
        if partner is None:
            return usual
        done = len(counted(tuple(map_set_to_fact(s) for s in item.sets)))
        theirs = len(counted(tuple(map_set_to_fact(s) for s in partner.sets)))
        left = partner.plan is None or theirs < partner.plan.sets
        if left and theirs < done:
            return 0  # the partner's turn
        if left or workout.exercises.index(item) > workout.exercises.index(partner):
            return (await self._preferences.get_coach(user_id)).pair_rest_seconds
        return usual

    async def add(
        self,
        user_id: int,
        workout_id: int,
        workout_exercise_id: int,
        values: SetValues,
        client_key: str,
        start_rest: bool,
        now: datetime,
    ) -> None:
        workout = await self._workout(user_id, workout_id)
        item = find_item(workout, workout_exercise_id)
        if any(s.client_key == client_key for s in item.sets):
            return  # a repeated request
        await self._log.add_set(item.id, _normalized(values), client_key, now)
        if workout.is_active:
            await self._messages.clear(user_id)
            rest = None
            if start_rest:
                settings = await self._preferences.get_settings(user_id)
                exercise = await self._exercises.get_visible(item.exercise_id, user_id)
                if exercise is None:
                    raise ExerciseNotFoundError
                if values.type == SetType.WARMUP:
                    seconds = self._rest_rules.warmup(settings)
                else:
                    chosen = item.plan.rest_seconds if item.plan else None
                    usual = self._rest_rules.working(chosen, exercise.is_compound, settings)
                    # Read again: the set just recorded counts.
                    fresh = await self._workout(user_id, workout_id)
                    seconds = await self._pair_rest(user_id, fresh, item.id, usual)
                    if seconds > 0:
                        done = counted(
                            tuple(map_set_to_fact(s) for s in find_item(fresh, item.id).sets)
                        )
                        seconds += extra_seconds(
                            await self._preferences.get_coach(user_id),
                            await self._exercise_settings.get(user_id, exercise.id),
                            len(done),
                            item.plan.sets if item.plan else None,
                        )
                if seconds > 0:
                    rest = RestEntity(now + timedelta(seconds=seconds), seconds, item.id)
                    if settings.bot_messages:
                        await self._messages.schedule(
                            user_id, exercise.name, len(item.sets) + 2, rest.ends_at
                        )
            await self._log.set_rest(workout.id, rest)
            await self._settle_warmups(user_id, workout.id, item.id)
        await self._uow.commit()

    async def update(self, user_id: int, workout_id: int, set_id: int, values: SetValues) -> None:
        workout = await self._workout(user_id, workout_id)
        self._require_set(workout, set_id)
        await self._log.update_set(set_id, _normalized(values))
        await self._messages.request_deletion(user_id)
        await self._uow.commit()

    async def delete(self, user_id: int, workout_id: int, set_id: int) -> bool:
        """Return False when the finished workout had nothing else and was dropped."""
        workout = await self._workout(user_id, workout_id)
        self._require_set(workout, set_id)
        await self._log.delete_set(set_id)
        total = sum(len(item.sets) for item in workout.exercises)
        keep = workout.is_active or total > 1
        if not keep:
            await self._log.delete(workout.id)
        await self._messages.request_deletion(user_id)
        await self._uow.commit()
        return keep

    async def reorder(
        self, user_id: int, workout_id: int, workout_exercise_id: int, ids: list[int]
    ) -> None:
        workout = await self._workout(user_id, workout_id)
        item = find_item(workout, workout_exercise_id)
        # IDs of other exercises are ignored; missing ones keep their order at the end.
        known = [s.id for s in item.sets]
        ordered = [i for i in dict.fromkeys(ids) if i in known]
        ordered += [i for i in known if i not in ordered]
        if ordered:
            await self._log.reorder_sets(item.id, ordered)
        await self._uow.commit()

    @staticmethod
    def _require_set(workout: WorkoutEntity, set_id: int) -> None:
        if not any(s.id == set_id for item in workout.exercises for s in item.sets):
            raise WorkoutNotFoundError
