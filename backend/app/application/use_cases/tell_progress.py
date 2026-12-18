import logging

from app.application.use_cases.get_progress_changes import GetProgressChanges
from app.domain.interfaces.messenger import IMessenger
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.services.progress_message import ProgressLine, progress_message

_logger = logging.getLogger(__name__)


class TellProgress:
    """The bot tells which exercises changed their progress after a workout."""

    def __init__(
        self,
        preferences: IPreferencesRepository,
        changes: GetProgressChanges,
        messenger: IMessenger,
    ) -> None:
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
                        c.name, c.before.value, c.after.value, c.level_before, c.level_after
                    )
                    for c in changes
                ],
                language,
                unit,
            )
        except Exception:
            _logger.exception("progress message failed")
            return None

    async def send(self, telegram_id: int, text: str, language: str) -> None:
        try:
            await self._messenger.send_reminder(telegram_id, text, "", language)
        except Exception:
            _logger.warning("progress message was not sent", exc_info=True)
