from dataclasses import replace
from datetime import datetime, timedelta

from app.domain.entities.exercise import ExerciseSettingsEntity
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.rest_message_repository import IRestMessageRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.interfaces.workout_repository import IWorkoutRepository

_LIMIT_SECONDS = 900


class ControlRest:
    def __init__(
        self,
        log: IWorkoutLogRepository,
        locks: IWorkoutRepository,
        exercise_settings: IExerciseSettingsRepository,
        messages: IRestMessageRepository,
        uow: IUnitOfWork,
    ) -> None:
        self._log = log
        self._locks = locks
        self._exercise_settings = exercise_settings
        self._messages = messages
        self._uow = uow

    async def adjust(self, user_id: int, delta: int, now: datetime) -> None:
        """Lengthen or shorten the running rest and remember the new length."""
        await self._locks.lock_user(user_id)
        workout = await self._log.active(user_id)
        if workout is None or workout.rest is None:
            return
        rest = workout.rest
        seconds = max(0, min(rest.seconds + delta, _LIMIT_SECONDS))
        ends_at = rest.ends_at + timedelta(seconds=seconds - rest.seconds)
        item = next((i for i in workout.exercises if i.id == rest.workout_exercise_id), None)
        # A warm-up rest has its own default and says nothing about the working one.
        warmup = bool(item and item.sets and item.sets[-1].values.type == "warmup")
        if item is not None and not warmup and seconds > 0:
            await self._log.set_exercise_rest(item.id, seconds)
            own = await self._exercise_settings.get(user_id, item.exercise_id)
            own = own or ExerciseSettingsEntity(None, None, None, None)
            await self._exercise_settings.save(
                user_id, item.exercise_id, replace(own, rest_seconds=seconds)
            )
        if seconds == 0 or ends_at <= now:
            await self._log.set_rest(workout.id, None)
            await self._messages.clear(user_id)
        else:
            await self._log.set_rest(workout.id, replace(rest, seconds=seconds, ends_at=ends_at))
            await self._messages.reschedule(user_id, ends_at)
        await self._uow.commit()

    async def skip(self, user_id: int) -> None:
        await self._locks.lock_user(user_id)
        workout = await self._log.active(user_id)
        if workout is not None:
            await self._log.set_rest(workout.id, None)
        await self._messages.clear(user_id)
        await self._uow.commit()

    async def seen(self, user_id: int) -> None:
        """The user is looking at the app, so the sent message has done its job."""
        await self._messages.request_deletion(user_id)
        await self._uow.commit()
