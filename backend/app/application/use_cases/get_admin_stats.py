from datetime import datetime

from app.domain.entities.admin_stats import (
    AccessRequestRow,
    AdminStats,
    PersonDetail,
    PersonRow,
)
from app.domain.entities.survey import SurveyOverview
from app.domain.exceptions import AccessDeniedError
from app.domain.interfaces.admin_stats_repository import IAdminStatsRepository
from app.domain.interfaces.survey_repository import ISurveyRepository
from app.domain.services.survey_script import build_overview


class GetAdminStats:
    """The owner's numbers. Only an admin reads them; "without me" leaves out admin accounts."""

    def __init__(
        self,
        stats: IAdminStatsRepository,
        survey: ISurveyRepository,
        admin_telegram_ids: frozenset[int],
        max_days: int,
    ) -> None:
        self._stats = stats
        self._survey = survey
        self._admins = admin_telegram_ids
        self._max_days = max_days

    def _check(self, telegram_id: int) -> None:
        if telegram_id not in self._admins:
            raise AccessDeniedError

    def _excluded(self, without_me: bool) -> frozenset[int]:
        return self._admins if without_me else frozenset()

    async def stats(
        self, telegram_id: int, now: datetime, days: int, without_me: bool
    ) -> AdminStats:
        self._check(telegram_id)
        days = max(1, min(days, self._max_days))
        return await self._stats.stats(now, days, self._excluded(without_me))

    async def people(self, telegram_id: int, now: datetime, without_me: bool) -> list[PersonRow]:
        self._check(telegram_id)
        return await self._stats.people(now, self._excluded(without_me))

    async def person(self, telegram_id: int, now: datetime, user_id: int) -> PersonDetail | None:
        self._check(telegram_id)
        return await self._stats.person(now, user_id)

    async def access_requests(self, telegram_id: int, limit: int) -> list[AccessRequestRow]:
        self._check(telegram_id)
        return await self._stats.access_requests(limit)

    async def survey(self, telegram_id: int, without_me: bool, texts_limit: int) -> SurveyOverview:
        self._check(telegram_id)
        totals = await self._survey.totals(self._excluded(without_me), texts_limit)
        return build_overview(totals)
