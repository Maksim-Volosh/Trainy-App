from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal

from app.domain.entities.body_weight import BodyWeightEntity


class IBodyWeightRepository(ABC):
    @abstractmethod
    async def upsert(self, user_id: int, on: date, kg: Decimal) -> BodyWeightEntity:
        """One weighing a day: a second one on the same day replaces the first."""

    @abstractmethod
    async def list(self, user_id: int) -> list[BodyWeightEntity]:
        """Oldest first."""

    @abstractmethod
    async def delete(self, user_id: int, weighing_id: int) -> bool: ...
