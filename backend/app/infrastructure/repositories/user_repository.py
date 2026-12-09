from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.user import NewUserEntity, UserEntity
from app.domain.interfaces.user_repository import IUserRepository
from app.infrastructure.models import UserModel


def map_model_to_entity(model: UserModel) -> UserEntity:
    return UserEntity(id=model.id, telegram_id=model.telegram_id, first_name=model.first_name)


class UserRepository(IUserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_telegram_id(self, telegram_id: int) -> UserEntity | None:
        query = select(UserModel).where(UserModel.telegram_id == telegram_id)
        model = await self._session.scalar(query)
        return None if model is None else map_model_to_entity(model)

    async def create_if_absent(self, user: NewUserEntity) -> UserEntity | None:
        query = (
            insert(UserModel)
            .values(telegram_id=user.telegram_id, first_name=user.first_name)
            .on_conflict_do_nothing(index_elements=[UserModel.telegram_id])
            .returning(UserModel)
        )
        model = await self._session.scalar(query)
        return None if model is None else map_model_to_entity(model)

    async def update_first_name(self, user_id: int, first_name: str) -> None:
        query = update(UserModel).where(UserModel.id == user_id).values(first_name=first_name)
        await self._session.execute(query)
