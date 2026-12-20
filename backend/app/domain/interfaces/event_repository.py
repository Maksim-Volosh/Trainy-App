from abc import ABC, abstractmethod


class IEventRepository(ABC):
    @abstractmethod
    async def add(self, user_id: int, name: str, detail: str | None) -> None: ...
