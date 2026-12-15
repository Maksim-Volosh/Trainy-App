from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.user_repository import IUserRepository


class DeleteAccount:
    """Everything of the user goes: workouts, programs, own exercises, settings, the account."""

    def __init__(self, users: IUserRepository, uow: IUnitOfWork) -> None:
        self._users = users
        self._uow = uow

    async def execute(self, user_id: int) -> None:
        await self._users.delete(user_id)
        await self._uow.commit()
