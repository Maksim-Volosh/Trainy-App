from abc import ABC, abstractmethod
from datetime import datetime

from app.domain.entities.feedback import AdminOverview, FeedbackEntity, NewFeedbackEntity


class IFeedbackRepository(ABC):
    @abstractmethod
    async def create(self, feedback: NewFeedbackEntity) -> FeedbackEntity: ...

    @abstractmethod
    async def claim_unsent(self, now: datetime) -> list[FeedbackEntity]:
        """Mark what the owner has not been told about as told and return it, oldest first."""

    @abstractmethod
    async def overview(self, since: datetime, feedback_limit: int) -> AdminOverview:
        """Counts, every user with the activity and the latest feedback, newest first."""
