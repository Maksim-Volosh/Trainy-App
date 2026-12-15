import logging
from datetime import datetime

from app.domain.entities.feedback import FeedbackEntity, FeedbackKind
from app.domain.interfaces.feedback_repository import IFeedbackRepository
from app.domain.interfaces.messenger import IMessenger
from app.domain.interfaces.unit_of_work import IUnitOfWork

_logger = logging.getLogger(__name__)
_LABELS = {
    FeedbackKind.BUG: "Ошибка",
    FeedbackKind.IDEA: "Идея",
    FeedbackKind.QUESTION: "Вопрос",
}


def feedback_text(item: FeedbackEntity) -> str:
    return f"{_LABELS[item.kind]} от {item.user_name} (версия {item.app_version}):\n\n{item.text}"


class SendFeedbackToOwner:
    """One pass of the bot worker: new feedback goes to the admins as a message."""

    def __init__(
        self,
        feedback: IFeedbackRepository,
        messenger: IMessenger,
        uow: IUnitOfWork,
        admin_telegram_ids: frozenset[int],
    ) -> None:
        self._feedback = feedback
        self._messenger = messenger
        self._uow = uow
        self._admin_telegram_ids = admin_telegram_ids

    async def execute(self, now: datetime) -> int:
        """Return how many messages were claimed."""
        if not self._admin_telegram_ids:
            return 0
        # Claimed first: a failure to send must not repeat the message every minute.
        items = await self._feedback.claim_unsent(now)
        await self._uow.commit()
        for item in items:
            for telegram_id in sorted(self._admin_telegram_ids):
                try:
                    await self._messenger.send_reminder(telegram_id, feedback_text(item), "")
                except Exception:
                    _logger.warning("Feedback %s was not sent", item.id, exc_info=True)
        return len(items)
