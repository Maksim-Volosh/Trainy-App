from datetime import datetime, timedelta

from app.domain.entities.feedback import AdminOverview
from app.domain.exceptions import AccessDeniedError
from app.domain.interfaces.feedback_repository import IFeedbackRepository

_WEEK = timedelta(days=7)


class GetAdminOverview:
    def __init__(
        self,
        feedback: IFeedbackRepository,
        admin_telegram_ids: frozenset[int],
        feedback_limit: int,
    ) -> None:
        self._feedback = feedback
        self._admin_telegram_ids = admin_telegram_ids
        self._feedback_limit = feedback_limit

    def is_admin(self, telegram_id: int) -> bool:
        return telegram_id in self._admin_telegram_ids

    async def execute(self, telegram_id: int, now: datetime) -> AdminOverview:
        if not self.is_admin(telegram_id):
            raise AccessDeniedError
        return await self._feedback.overview(now - _WEEK, self._feedback_limit)
