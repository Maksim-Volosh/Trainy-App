from dataclasses import asdict
from datetime import date

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.limit import LimitEntity, NewLimitEntity
from app.domain.entities.preferences import Area
from app.domain.interfaces.limit_repository import ILimitRepository
from app.infrastructure.models import LimitModel


def map_model_to_limit(model: LimitModel) -> LimitEntity:
    return LimitEntity(
        id=model.id,
        user_id=model.user_id,
        area=Area(model.area),
        exercise_id=model.exercise_id,
        workout_id=model.workout_id,
        started_on=model.started_on,
        ask_on=model.ask_on,
    )


class LimitRepository(ILimitRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_active(self, user_id: int) -> list[LimitEntity]:
        found = await self._session.scalars(
            select(LimitModel)
            .where(LimitModel.user_id == user_id, LimitModel.ended_on.is_(None))
            .order_by(LimitModel.started_on, LimitModel.id)
            .execution_options(populate_existing=True)
        )
        return [map_model_to_limit(model) for model in found]

    async def create(self, limit: NewLimitEntity) -> int:
        model = LimitModel(**asdict(limit))
        self._session.add(model)
        await self._session.flush()
        return model.id

    async def postpone(self, limit_id: int, ask_on: date) -> None:
        await self._session.execute(
            update(LimitModel).where(LimitModel.id == limit_id).values(ask_on=ask_on)
        )

    async def end(self, limit_id: int, ended_on: date) -> None:
        await self._session.execute(
            update(LimitModel).where(LimitModel.id == limit_id).values(ended_on=ended_on)
        )
