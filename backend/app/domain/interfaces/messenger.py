from abc import ABC, abstractmethod


class IMessenger(ABC):
    @abstractmethod
    async def send_rest_over(self, telegram_id: int, language: str) -> int:
        """Return the ID of the sent message."""

    @abstractmethod
    async def send_reminder(
        self, telegram_id: int, text: str, app_url: str, language: str = "ru"
    ) -> None:
        """A message with a button that opens the app (no button when app_url is empty)."""

    @abstractmethod
    async def close(self) -> None: ...

    @abstractmethod
    async def delete(self, telegram_id: int, message_id: int) -> None: ...

    @abstractmethod
    async def send_file(self, telegram_id: int, name: str, content: bytes) -> None: ...
