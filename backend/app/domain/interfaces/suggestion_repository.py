from abc import ABC, abstractmethod

from app.domain.entities.suggestion import NewSuggestionEntity


class ISuggestionRepository(ABC):
    @abstractmethod
    async def add_if_new(self, suggestion: NewSuggestionEntity) -> bool:
        """Return False when the same suggestion is already recorded."""
