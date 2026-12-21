from abc import ABC, abstractmethod
from datetime import date

from app.domain.entities.start_path import PathState


class IStartPathRepository(ABC):
    """What the app remembers about the path of a user, kept with the other coach settings."""

    @abstractmethod
    async def get(self, user_id: int) -> PathState: ...

    @abstractmethod
    async def claim_first_view(
        self,
        user_id: int,
        day: date,
        seen: tuple[str, ...],
        celebrated: tuple[str, ...],
        hidden: bool,
    ) -> bool:
        """Remember the first showing; True for the one caller that got there first."""

    @abstractmethod
    async def save(self, user_id: int, state: PathState) -> None: ...
