from datetime import datetime

from sqlalchemy import ColumnElement, delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.rest_message import RestMessageEntity
from app.domain.interfaces.rest_message_repository import IRestMessageRepository
from app.infrastructure.models import RestMessageModel, UserModel


class RestMessageRepository(IRestMessageRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def clear(self, user_id: int) -> None:
        await self._session.execute(
            delete(RestMessageModel).where(
                RestMessageModel.user_id == user_id, RestMessageModel.message_id.is_(None)
            )
        )
        await self.request_deletion(user_id)

    async def schedule(
        self, user_id: int, exercise_name: str, set_number: int, fire_at: datetime
    ) -> None:
        self._session.add(
            RestMessageModel(
                user_id=user_id,
                exercise_name=exercise_name,
                set_number=set_number,
                fire_at=fire_at,
                delete_requested=False,
            )
        )
        await self._session.flush()

    async def reschedule(self, user_id: int, fire_at: datetime) -> None:
        await self._session.execute(
            update(RestMessageModel)
            .where(RestMessageModel.user_id == user_id, RestMessageModel.message_id.is_(None))
            .values(fire_at=fire_at)
        )

    async def request_deletion(self, user_id: int) -> None:
        await self._session.execute(
            update(RestMessageModel)
            .where(RestMessageModel.user_id == user_id, RestMessageModel.message_id.is_not(None))
            .values(delete_requested=True)
        )

    async def _lock(self, *conditions: ColumnElement[bool]) -> list[RestMessageEntity]:
        # SKIP LOCKED: a second worker would take other rows instead of waiting.
        statement = (
            select(RestMessageModel, UserModel.telegram_id, UserModel.language)
            .join(UserModel, UserModel.id == RestMessageModel.user_id)
            .where(*conditions)
            .order_by(RestMessageModel.fire_at)
            .with_for_update(of=RestMessageModel, skip_locked=True)
        )
        return [
            RestMessageEntity(
                model.id,
                telegram_id,
                model.exercise_name,
                model.set_number,
                model.message_id,
                language or "ru",
            )
            for model, telegram_id, language in await self._session.execute(statement)
        ]

    async def lock_due_to_send(self, now: datetime) -> list[RestMessageEntity]:
        return await self._lock(
            RestMessageModel.message_id.is_(None), RestMessageModel.fire_at <= now
        )

    async def lock_due_to_delete(self, sent_before: datetime) -> list[RestMessageEntity]:
        return await self._lock(
            RestMessageModel.message_id.is_not(None),
            or_(RestMessageModel.delete_requested, RestMessageModel.sent_at <= sent_before),
        )

    async def mark_sent(self, message: int, telegram_message_id: int, now: datetime) -> None:
        await self._session.execute(
            update(RestMessageModel)
            .where(RestMessageModel.id == message)
            .values(message_id=telegram_message_id, sent_at=now)
        )

    async def remove(self, message: int) -> None:
        await self._session.execute(delete(RestMessageModel).where(RestMessageModel.id == message))
