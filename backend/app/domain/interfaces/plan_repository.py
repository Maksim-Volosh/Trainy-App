from abc import ABC, abstractmethod

from app.domain.entities.plan import PlanChangeEntity


class IPlanRepository(ABC):
    @abstractmethod
    async def list_all(self, user_id: int) -> list[PlanChangeEntity]: ...

    @abstractmethod
    async def save(self, user_id: int, change: PlanChangeEntity) -> None:
        """Store the change, replacing an earlier one of the same planned workout."""
