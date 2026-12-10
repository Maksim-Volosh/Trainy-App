from abc import ABC, abstractmethod


class IMessenger(ABC):
    @abstractmethod
    async def send_rest_over(self, telegram_id: int, exercise_name: str, set_number: int) -> int:
        """Return the ID of the sent message."""

    @abstractmethod
    async def close(self) -> None: ...

    @abstractmethod
    async def delete(self, telegram_id: int, message_id: int) -> None: ...

    @abstractmethod
    async def send_file(self, telegram_id: int, name: str, content: bytes) -> None: ...
