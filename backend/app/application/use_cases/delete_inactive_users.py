import logging
from datetime import datetime, timedelta

from app.application.use_cases.delete_account import DeleteAccount
from app.domain.entities.user import InactiveUserEntity
from app.domain.interfaces.messenger import IMessenger
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.user_repository import IUserRepository
from app.domain.services.bot_texts import INACTIVE_WARNING, pick

_logger = logging.getLogger(__name__)


class DeleteInactiveUsers:
    """One pass of the bot worker: warn those who have not come for long, then delete them.

    The deletion happens only when the warning is older than the warning period and the user
    has not opened the app since it, whether or not the message reached them.
    """

    def __init__(
        self,
        users: IUserRepository,
        delete_account: DeleteAccount,
        messenger: IMessenger,
        uow: IUnitOfWork,
        inactive_days: int,
        warning_days: int,
    ) -> None:
        self._users = users
        self._delete_account = delete_account
        self._messenger = messenger
        self._uow = uow
        self._inactive = timedelta(days=inactive_days)
        self._warning = timedelta(days=warning_days)

    async def _warn(self, user: InactiveUserEntity, now: datetime, app_url: str) -> None:
        # Remembered first: a failure to send must not turn into a message every minute.
        await self._users.mark_warned(user.user_id, now)
        await self._uow.commit()
        text = pick(INACTIVE_WARNING, user.language).format(days=self._warning.days)
        await self._messenger.send_reminder(user.telegram_id, text, app_url, user.language)

    async def execute(self, now: datetime, app_url: str) -> tuple[int, int]:
        """Return how many users were warned and how many were deleted."""
        warned = deleted = 0
        for user in await self._users.list_inactive(now - (self._inactive - self._warning)):
            try:
                if user.warned_at is None or user.warned_at < user.last_seen_at:
                    await self._warn(user, now, app_url)
                    warned += 1
                elif now - user.warned_at >= self._warning and (
                    now - user.last_seen_at >= self._inactive
                ):
                    await self._delete_account.execute(user.user_id)
                    deleted += 1
            except Exception:
                _logger.warning("Inactive user %s was not handled", user.user_id, exc_info=True)
        return warned, deleted
