import logging
from datetime import datetime

from app.domain.entities.preferences import ReminderState
from app.domain.interfaces.messenger import IMessenger
from app.domain.interfaces.plan_repository import IPlanRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.reminder import due_reminder, reminder_text
from app.domain.services.stage import active_program

_logger = logging.getLogger(__name__)


class SendReminders:
    """One pass of the bot worker: remind those whose time has come, at most once a day."""

    def __init__(
        self,
        preferences: IPreferencesRepository,
        log: IWorkoutLogRepository,
        programs: IProgramRepository,
        plans: IPlanRepository,
        messenger: IMessenger,
        uow: IUnitOfWork,
    ) -> None:
        self._preferences = preferences
        self._log = log
        self._programs = programs
        self._plans = plans
        self._messenger = messenger
        self._uow = uow

    async def execute(self, now: datetime, app_url: str) -> int:
        """Return how many reminders were sent."""
        sent = 0
        for target in await self._preferences.list_reminder_targets():
            try:
                reminder = due_reminder(
                    now,
                    target.coach,
                    target.state,
                    await self._log.list_all(target.user_id),
                    await active_program(self._programs, target.user_id),
                    await self._plans.list_all(target.user_id),
                )
                if reminder is None:
                    continue
                # Remembered first: a failure to send must not turn into a message every minute.
                await self._preferences.save_reminder_state(
                    target.user_id, ReminderState(reminder.today, reminder.streak)
                )
                await self._uow.commit()
                await self._messenger.send_reminder(
                    target.telegram_id,
                    reminder_text(reminder, target.language),
                    app_url,
                    target.language,
                )
                sent += 1
            except Exception:
                _logger.warning("Reminder for user %s failed", target.user_id, exc_info=True)
        return sent
