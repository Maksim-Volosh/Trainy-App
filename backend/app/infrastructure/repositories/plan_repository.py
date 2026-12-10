from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.plan import PlanChangeEntity
from app.domain.interfaces.plan_repository import IPlanRepository
from app.engine.types import BreakReason
from app.infrastructure.models import PlanChangeModel


def map_model_to_change(model: PlanChangeModel) -> PlanChangeEntity:
    return PlanChangeEntity(
        day_id=model.day_id,
        original_date=model.original_date,
        moved_to=model.moved_to,
        reason=None if model.reason is None else BreakReason(model.reason),
    )


class PlanRepository(IPlanRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_all(self, user_id: int) -> list[PlanChangeEntity]:
        statement = (
            select(PlanChangeModel)
            .where(PlanChangeModel.user_id == user_id)
            .order_by(PlanChangeModel.original_date, PlanChangeModel.id)
        )
        return [map_model_to_change(m) for m in await self._session.scalars(statement)]

    async def save(self, user_id: int, change: PlanChangeEntity) -> None:
        values = {"moved_to": change.moved_to, "reason": change.reason}
        statement = insert(PlanChangeModel).values(
            user_id=user_id,
            day_id=change.day_id,
            original_date=change.original_date,
            **values,
        )
        await self._session.execute(
            statement.on_conflict_do_update(
                index_elements=["user_id", "day_id", "original_date"], set_=values
            )
        )
