from abc import ABC, abstractmethod
from datetime import date

from app.domain.entities.limit import LimitEntity, NewLimitEntity


class ILimitRepository(ABC):
    @abstractmethod
    async def list_active(self, user_id: int) -> list[LimitEntity]:
        """The limits not ended yet, oldest first."""

    @abstractmethod
    async def create(self, limit: NewLimitEntity) -> int: ...

    @abstractmethod
    async def postpone(self, limit_id: int, ask_on: date) -> None: ...

    @abstractmethod
    async def end(self, limit_id: int, ended_on: date) -> None: ...
