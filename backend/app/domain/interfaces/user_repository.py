from abc import ABC, abstractmethod

from app.domain.entities.user import NewUserEntity, UserEntity


class IUserRepository(ABC):
    @abstractmethod
    async def get_by_telegram_id(self, telegram_id: int) -> UserEntity | None: ...

    @abstractmethod
    async def create_if_absent(self, user: NewUserEntity) -> UserEntity | None:
        """Return None when a user with this Telegram ID already exists."""

    @abstractmethod
    async def update_first_name(self, user_id: int, first_name: str) -> None: ...
