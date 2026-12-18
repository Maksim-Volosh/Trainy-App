from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.access_request import (
    AccessRequestEntity,
    AccessStatus,
    NewAccessRequestEntity,
)
from app.domain.interfaces.access_request_repository import IAccessRequestRepository
from app.infrastructure.models import AccessRequestModel


def map_model_to_entity(model: AccessRequestModel) -> AccessRequestEntity:
    return AccessRequestEntity(
        id=model.id,
        telegram_id=model.telegram_id,
        first_name=model.first_name,
        username=model.username,
        language=model.language,
        status=AccessStatus(model.status),
        created_at=model.created_at,
        decided_at=model.decided_at,
    )


class AccessRequestRepository(IAccessRequestRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_telegram_id(self, telegram_id: int) -> AccessRequestEntity | None:
        query = select(AccessRequestModel).where(AccessRequestModel.telegram_id == telegram_id)
        model = await self._session.scalar(query)
        return None if model is None else map_model_to_entity(model)

    async def submit(
        self, request: NewAccessRequestEntity, now: datetime, retry_before: datetime
    ) -> AccessRequestEntity | None:
        values = {
            "first_name": request.first_name,
            "username": request.username,
            "language": request.language,
            "status": AccessStatus.PENDING,
            "created_at": now,
            "decided_at": None,
        }
        query = (
            insert(AccessRequestModel)
            .values(telegram_id=request.telegram_id, **values)
            .on_conflict_do_update(
                index_elements=[AccessRequestModel.telegram_id],
                set_=values,
                where=(AccessRequestModel.status == AccessStatus.DENIED)
                & (AccessRequestModel.decided_at <= retry_before),
            )
            .returning(AccessRequestModel)
        )
        model = await self._session.scalar(query)
        return None if model is None else map_model_to_entity(model)

    async def decide(
        self, telegram_id: int, status: AccessStatus, now: datetime
    ) -> AccessRequestEntity | None:
        query = (
            update(AccessRequestModel)
            .where(
                AccessRequestModel.telegram_id == telegram_id,
                AccessRequestModel.status == AccessStatus.PENDING,
            )
            .values(status=status, decided_at=now)
            .returning(AccessRequestModel)
        )
        model = await self._session.scalar(query)
        return None if model is None else map_model_to_entity(model)

    async def is_approved(self, telegram_id: int) -> bool:
        query = select(AccessRequestModel.id).where(
            AccessRequestModel.telegram_id == telegram_id,
            AccessRequestModel.status == AccessStatus.APPROVED,
        )
        return await self._session.scalar(query) is not None
