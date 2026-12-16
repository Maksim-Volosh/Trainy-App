from collections.abc import Callable
from datetime import datetime, timedelta

from app.application.services.init_data import InitDataVerifier
from app.application.use_cases.register_user import RegisterUser
from app.domain.entities.user import UserEntity
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.user_repository import IUserRepository


class AuthenticateUser:
    def __init__(
        self,
        verifier: InitDataVerifier,
        register_user: RegisterUser,
        users: IUserRepository,
        uow: IUnitOfWork,
        clock: Callable[[], datetime],
        seen_interval: timedelta,
    ) -> None:
        self._verifier = verifier
        self._register_user = register_user
        self._users = users
        self._uow = uow
        self._clock = clock
        self._seen_interval = seen_interval

    async def execute(self, init_data: str, language: str | None = None) -> UserEntity:
        user = await self._register_user.execute(self._verifier.verify(init_data))
        changed = await self._users.touch_last_seen(user.id, self._clock(), self._seen_interval)
        if language in ("ru", "en") and user.language != language:
            changed = await self._users.set_language(user.id, language) or changed
        if changed:
            await self._uow.commit()
        return user
