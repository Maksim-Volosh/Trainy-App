from abc import ABC, abstractmethod

from app.domain.entities.suggestion import NewSuggestionEntity


class ISuggestionRepository(ABC):
    @abstractmethod
    async def add_if_new(self, suggestion: NewSuggestionEntity) -> tuple[int, bool]:
        """The ID of this suggestion in the journal and whether it was added now."""

    @abstractmethod
    async def set_outcome(self, suggestion_id: int, workout_id: int, outcome: str) -> None: ...
