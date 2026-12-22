from abc import ABC, abstractmethod

from app.domain.entities.survey import SurveyStep


class IMessenger(ABC):
    @abstractmethod
    async def send_rest_over(self, telegram_id: int, language: str) -> int:
        """Return the ID of the sent message."""

    @abstractmethod
    async def send_reminder(
        self,
        telegram_id: int,
        text: str,
        app_url: str,
        language: str = "ru",
        *,
        html: bool = False,
    ) -> None:
        """A message with a button that opens the app (no button when app_url is empty).

        With `html` the text has Telegram tags, and what people wrote in it is escaped already.
        """

    @abstractmethod
    async def send_survey(self, telegram_id: int, step: SurveyStep, app_url: str) -> None:
        """A message of the survey with its buttons."""

    @abstractmethod
    async def close(self) -> None: ...

    @abstractmethod
    async def delete(self, telegram_id: int, message_id: int) -> None: ...

    @abstractmethod
    async def send_file(self, telegram_id: int, name: str, content: bytes) -> None: ...
