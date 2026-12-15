from datetime import date
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.body_weight import BodyWeightEntity
from app.domain.interfaces.body_weight_repository import IBodyWeightRepository
from app.infrastructure.models.body_weight import BodyWeightModel


def map_model_to_entity(model: BodyWeightModel) -> BodyWeightEntity:
    return BodyWeightEntity(id=model.id, weighed_on=model.weighed_on, kg=model.kg)


class BodyWeightRepository(IBodyWeightRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upsert(self, user_id: int, on: date, kg: Decimal) -> BodyWeightEntity:
        statement = (
            insert(BodyWeightModel)
            .values(user_id=user_id, weighed_on=on, kg=kg)
            .on_conflict_do_update(constraint="uq_body_weights_user_day", set_={"kg": kg})
            .returning(BodyWeightModel)
        )
        model = (await self._session.scalars(statement)).one()
        return map_model_to_entity(model)

    async def list(self, user_id: int) -> list[BodyWeightEntity]:
        statement = (
            select(BodyWeightModel)
            .where(BodyWeightModel.user_id == user_id)
            .order_by(BodyWeightModel.weighed_on)
        )
        return [map_model_to_entity(m) for m in (await self._session.scalars(statement)).all()]

    async def delete(self, user_id: int, weighing_id: int) -> bool:
        statement = (
            delete(BodyWeightModel)
            .where(BodyWeightModel.id == weighing_id, BodyWeightModel.user_id == user_id)
            .returning(BodyWeightModel.id)
        )
        return (await self._session.scalar(statement)) is not None
