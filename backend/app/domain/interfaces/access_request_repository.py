from abc import ABC, abstractmethod
from datetime import datetime

from app.domain.entities.access_request import (
    AccessRequestEntity,
    AccessStatus,
    NewAccessRequestEntity,
)


class IAccessRequestRepository(ABC):
    @abstractmethod
    async def get_by_telegram_id(self, telegram_id: int) -> AccessRequestEntity | None: ...

    @abstractmethod
    async def submit(
        self, request: NewAccessRequestEntity, now: datetime, retry_before: datetime
    ) -> AccessRequestEntity | None:
        """Open a pending request; None if waiting, approved, or denied after `retry_before`."""

    @abstractmethod
    async def decide(
        self, telegram_id: int, status: AccessStatus, now: datetime
    ) -> AccessRequestEntity | None:
        """Approve or deny a pending request; None if it is not pending (someone was first)."""

    @abstractmethod
    async def is_approved(self, telegram_id: int) -> bool: ...
