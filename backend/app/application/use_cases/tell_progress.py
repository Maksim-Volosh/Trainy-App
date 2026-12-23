import logging

from app.application.use_cases.get_progress_changes import GetProgressChanges
from app.domain.entities.workout import WorkoutSource
from app.domain.interfaces.messenger import IMessenger
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.bot_texts import FIRST_WORKOUT, SECOND_WORKOUT, pick
from app.domain.services.progress_message import ProgressLine, progress_message

_logger = logging.getLogger(__name__)


class TellProgress:
    """The bot tells which exercises changed their progress after a workout."""

    def __init__(
        self,
        preferences: IPreferencesRepository,
        changes: GetProgressChanges,
        messenger: IMessenger,
        log: IWorkoutLogRepository,
    ) -> None:
        self._log = log
        self._preferences = preferences
        self._changes = changes
        self._messenger = messenger

    async def prepare(
        self, user_id: int, workout_id: int, language: str, unit: str = "kg"
    ) -> str | None:
        """The text to send, or None when there is nothing to tell or the user turned it off.

        Never a reason to fail the finish of a workout.
        """
        try:
            if not (await self._preferences.get_coach(user_id)).progress_messages:
                return None
            changes = await self._changes.execute(user_id, workout_id)
            return progress_message(
                [
                    ProgressLine(
                        c.name,
                        c.before.value,
                        c.after.value,
                        c.level_before,
                        c.level_after,
                        None if c.steady is None else c.steady.value,
                    )
                    for c in changes
                ],
                language,
                unit,
            )
        except Exception:
            _logger.exception("progress message failed")
            return None

    async def first_steps(self, user_id: int, language: str) -> str | None:
        """After the first and the second own workout of someone who brought no history."""
        try:
            if not (await self._preferences.get_coach(user_id)).progress_messages:
                return None
            workouts = await self._log.list_all(user_id)
            if any(w.source == WorkoutSource.IMPORT for w in workouts):
                return None
            own = sum(any(i.sets for i in w.exercises) for w in workouts)
            texts = {1: FIRST_WORKOUT, 2: SECOND_WORKOUT}.get(own)
            return None if texts is None else pick(texts, language)
        except Exception:
            _logger.exception("first steps message failed")
            return None

    async def send(self, telegram_id: int, text: str, language: str) -> None:
        try:
            await self._messenger.send_reminder(telegram_id, text, "", language, html=True)
        except Exception:
            _logger.warning("progress message was not sent", exc_info=True)
