from dataclasses import replace
from datetime import date
from decimal import Decimal

from app.domain.entities.body_weight import BodyWeightEntity
from app.domain.exceptions import BodyWeightNotFoundError
from app.domain.interfaces.body_weight_repository import IBodyWeightRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork


class _Sync:
    """The weight of the profile is the latest weighing: pull-ups and dips use it."""

    def __init__(
        self,
        weights: IBodyWeightRepository,
        preferences: IPreferencesRepository,
        uow: IUnitOfWork,
    ) -> None:
        self._weights = weights
        self._preferences = preferences
        self._uow = uow

    async def _sync_profile(self, user_id: int) -> None:
        rows = await self._weights.list(user_id)
        if not rows:
            return
        profile = await self._preferences.get_profile(user_id)
        latest = rows[-1].kg
        if profile.body_weight != latest:
            await self._preferences.save_profile(user_id, replace(profile, body_weight=latest))


class RecordBodyWeight(_Sync):
    async def execute(
        self, user_id: int, today: date, kg: Decimal, on: date | None
    ) -> list[BodyWeightEntity]:
        day = min(on or today, today)
        await self._weights.upsert(user_id, day, kg)
        await self._sync_profile(user_id)
        await self._uow.commit()
        return await self._weights.list(user_id)


class ListBodyWeights(_Sync):
    async def execute(self, user_id: int) -> list[BodyWeightEntity]:
        return await self._weights.list(user_id)


class DeleteBodyWeight(_Sync):
    async def execute(self, user_id: int, weighing_id: int) -> list[BodyWeightEntity]:
        if not await self._weights.delete(user_id, weighing_id):
            raise BodyWeightNotFoundError
        await self._sync_profile(user_id)
        await self._uow.commit()
        return await self._weights.list(user_id)
