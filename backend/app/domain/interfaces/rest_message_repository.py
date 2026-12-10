from abc import ABC, abstractmethod
from datetime import datetime

from app.domain.entities.rest_message import RestMessageEntity


class IRestMessageRepository(ABC):
    @abstractmethod
    async def clear(self, user_id: int) -> None:
        """Cancel what is waiting and ask to delete what was already sent."""

    @abstractmethod
    async def schedule(
        self, user_id: int, exercise_name: str, set_number: int, fire_at: datetime
    ) -> None: ...

    @abstractmethod
    async def reschedule(self, user_id: int, fire_at: datetime) -> None:
        """Move the message that is still waiting, if there is one."""

    @abstractmethod
    async def request_deletion(self, user_id: int) -> None:
        """The user is in the app: sent messages are not needed any more."""

    @abstractmethod
    async def lock_due_to_send(self, now: datetime) -> list[RestMessageEntity]: ...

    @abstractmethod
    async def lock_due_to_delete(self, sent_before: datetime) -> list[RestMessageEntity]: ...

    @abstractmethod
    async def mark_sent(self, message: int, telegram_message_id: int, now: datetime) -> None: ...

    @abstractmethod
    async def remove(self, message: int) -> None: ...
