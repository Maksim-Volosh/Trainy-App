from abc import ABC, abstractmethod

from app.domain.entities.imports import ImportEntity, NewImportEntity


class IImportRepository(ABC):
    @abstractmethod
    async def create(self, new_import: NewImportEntity) -> ImportEntity: ...

    @abstractmethod
    async def get(self, import_id: int, user_id: int) -> ImportEntity | None: ...

    @abstractmethod
    async def get_latest(self, user_id: int) -> ImportEntity | None: ...

    @abstractmethod
    async def get_applied_mappings(self, user_id: int) -> dict[str, int]:
        """Choices of earlier imports; later ones win."""

    @abstractmethod
    async def mark_applied(self, import_id: int, mapping: dict[str, int]) -> None: ...
