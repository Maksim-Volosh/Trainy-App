from datetime import datetime, timedelta

from app.application.services.workout_view import WorkoutViewBuilder
from app.domain.entities.workout import WorkoutEntity
from app.domain.exceptions import WorkoutNotFoundError
from app.domain.interfaces.rest_message_repository import IRestMessageRepository
from app.domain.interfaces.suggestion_repository import ISuggestionRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.interfaces.workout_repository import IWorkoutRepository
from app.domain.services.journal import map_set_to_fact
from app.engine.suggest import classify_outcome


class FinishWorkout:
    def __init__(
        self,
        log: IWorkoutLogRepository,
        locks: IWorkoutRepository,
        messages: IRestMessageRepository,
        journal: ISuggestionRepository,
        views: WorkoutViewBuilder,
        uow: IUnitOfWork,
        auto_finish_hours: int,
    ) -> None:
        self._log = log
        self._locks = locks
        self._messages = messages
        self._journal = journal
        self._views = views
        self._uow = uow
        self._idle = timedelta(hours=auto_finish_hours)

    async def execute(self, user_id: int, workout_id: int, now: datetime) -> bool:
        """Return False when there was nothing in the workout and it was dropped."""
        workout = await self._log.get(workout_id, user_id)
        if workout is None:
            raise WorkoutNotFoundError
        if not workout.is_active:
            return True
        return await self._close(user_id, workout, now)

    async def close_stale(self, user_id: int, now: datetime) -> None:
        """Finish a forgotten workout at the time of its last set."""
        workout = await self._log.active(user_id)
        if workout is None:
            return
        times = [s.done_at for item in workout.exercises for s in item.sets if s.done_at]
        last = max(times, default=workout.started_at)
        assert last is not None
        if now - last >= self._idle:
            await self._close(user_id, workout, last)

    async def _close(self, user_id: int, workout: WorkoutEntity, finished_at: datetime) -> bool:
        has_sets = any(item.sets for item in workout.exercises)
        outcomes = []
        if has_sets:
            view = await self._views.build(user_id, workout, await self._log.list_all(user_id))
            for exercise in view.exercises:
                suggestion = exercise.suggestion
                if suggestion is None or suggestion.entry is None:
                    continue
                done = tuple(map_set_to_fact(s) for s in exercise.item.sets)
                outcome = classify_outcome(suggestion.decision.weight, done)
                outcomes.append((suggestion.entry, outcome))
        await self._locks.lock_user(user_id)
        if not has_sets:
            # A set may have arrived while this request was getting here.
            current = await self._log.get(workout.id, user_id)
            if current is None or any(item.sets for item in current.exercises):
                return True
        for entry, outcome in outcomes:
            # Already there since the start, unless the exercise was added later.
            journal_id, _ = await self._journal.add_if_new(entry)
            await self._journal.set_outcome(journal_id, workout.id, outcome)
        if has_sets:
            await self._log.finish(workout.id, finished_at)
        else:
            await self._log.delete(workout.id)
        await self._messages.clear(user_id)
        await self._uow.commit()
        return has_sets
