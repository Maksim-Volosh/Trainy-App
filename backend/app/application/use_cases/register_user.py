from dataclasses import replace

from app.domain.entities.user import NewUserEntity, UserEntity
from app.domain.exceptions import AccessDeniedError
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.user_repository import IUserRepository


class RegisterUser:
    """Let a whitelisted Telegram account in, creating or refreshing its user."""

    def __init__(
        self,
        users: IUserRepository,
        uow: IUnitOfWork,
        allowed_telegram_ids: frozenset[int],
    ) -> None:
        self._users = users
        self._uow = uow
        self._allowed_telegram_ids = allowed_telegram_ids

    async def execute(self, telegram_user: NewUserEntity) -> UserEntity:
        if telegram_user.telegram_id not in self._allowed_telegram_ids:
            raise AccessDeniedError

        user = await self._users.get_by_telegram_id(telegram_user.telegram_id)
        if user is not None:
            if user.first_name != telegram_user.first_name:
                await self._users.update_first_name(user.id, telegram_user.first_name)
                await self._uow.commit()
                user = replace(user, first_name=telegram_user.first_name)
            return user

        user = await self._users.create_if_absent(telegram_user)
        if user is not None:
            await self._uow.commit()
            return user

        # A parallel request created the user between the two calls above.
        user = await self._users.get_by_telegram_id(telegram_user.telegram_id)
        assert user is not None
        return user
