from app.application.services.access_policy import AccessPolicy
from app.application.use_cases.register_user import RegisterUser
from app.domain.entities.user import NewUserEntity
from app.domain.interfaces.access_request_repository import IAccessRequestRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.user_repository import IUserRepository


class BotLanguage:
    """The language chosen in the bot: remembered, so the app does not ask it again."""

    def __init__(
        self,
        users: IUserRepository,
        requests: IAccessRequestRepository,
        policy: AccessPolicy,
        register_user: RegisterUser,
        uow: IUnitOfWork,
    ) -> None:
        self._users = users
        self._requests = requests
        self._policy = policy
        self._register_user = register_user
        self._uow = uow

    async def stored(self, telegram_id: int) -> str | None:
        """What the person chose before, in the app or in the bot; None if not yet."""
        user = await self._users.get_by_telegram_id(telegram_id)
        if user is not None and user.language is not None:
            return user.language
        request = await self._requests.get_by_telegram_id(telegram_id)
        return None if request is None else request.language

    async def choose(self, person: NewUserEntity, language: str) -> bool:
        """Remember the choice of a person who may use the app; say if they may."""
        if not await self._policy.is_allowed(person.telegram_id):
            return False
        user = await self._register_user.execute(person)
        if await self._users.set_language(user.id, language):
            await self._uow.commit()
        return True
