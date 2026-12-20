from abc import ABC, abstractmethod
from datetime import datetime

from app.domain.entities.admin_stats import (
    AccessRequestRow,
    AdminStats,
    PersonDetail,
    PersonRow,
)


class IAdminStatsRepository(ABC):
    @abstractmethod
    async def stats(self, now: datetime, days: int, excluded: frozenset[int]) -> AdminStats: ...

    @abstractmethod
    async def people(self, now: datetime, excluded: frozenset[int]) -> list[PersonRow]: ...

    @abstractmethod
    async def person(self, now: datetime, user_id: int) -> PersonDetail | None: ...

    @abstractmethod
    async def access_requests(self, limit: int) -> list[AccessRequestRow]: ...
