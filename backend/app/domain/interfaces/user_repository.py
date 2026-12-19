from abc import ABC, abstractmethod
from datetime import date, datetime, timedelta

from app.domain.entities.user import InactiveUserEntity, NewUserEntity, UserEntity


class IUserRepository(ABC):
    @abstractmethod
    async def get_by_telegram_id(self, telegram_id: int) -> UserEntity | None: ...

    @abstractmethod
    async def registered_on(self, user_id: int) -> date | None:
        """The day of the first visit; None if there is no such user."""

    @abstractmethod
    async def create_if_absent(self, user: NewUserEntity) -> UserEntity | None:
        """Return None when a user with this Telegram ID already exists."""

    @abstractmethod
    async def update_first_name(self, user_id: int, first_name: str) -> None: ...

    @abstractmethod
    async def set_language(self, user_id: int, language: str) -> bool:
        """Remember the language of the interface; say if it changed."""

    @abstractmethod
    async def touch_last_seen(self, user_id: int, now: datetime, interval: timedelta) -> bool:
        """Remember `now` unless it was remembered less than `interval` ago; say if it changed."""

    @abstractmethod
    async def save_consent(
        self, user_id: int, version: str, accepted_at: datetime, items: list[str]
    ) -> None:
        """Remember what the user agreed to; the earlier agreement goes to the history."""

    @abstractmethod
    async def list_inactive(self, seen_before: datetime) -> list[InactiveUserEntity]:
        """Users whose last visit (or registration) is older than `seen_before`."""

    @abstractmethod
    async def mark_warned(self, user_id: int, at: datetime) -> None: ...

    @abstractmethod
    async def delete(self, user_id: int) -> None:
        """Remove the user and everything of theirs."""
