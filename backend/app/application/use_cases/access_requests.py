from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from app.domain.entities.access_request import (
    AccessRequestEntity,
    AccessStatus,
    NewAccessRequestEntity,
)
from app.domain.interfaces.access_request_repository import IAccessRequestRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork


class RequestOutcome(StrEnum):
    SUBMITTED = "submitted"  # a new request: the owner has to be told
    PENDING = "pending"  # already waiting
    APPROVED = "approved"
    DENIED = "denied"  # denied recently: not yet time to ask again


@dataclass(frozen=True)
class RequestResult:
    outcome: RequestOutcome
    request: AccessRequestEntity


class RequestAccess:
    """A newcomer asks for access; after a denial they may ask again later."""

    def __init__(
        self,
        requests: IAccessRequestRepository,
        uow: IUnitOfWork,
        retry_after: timedelta,
    ) -> None:
        self._requests = requests
        self._uow = uow
        self._retry_after = retry_after

    async def execute(self, person: NewAccessRequestEntity, now: datetime) -> RequestResult:
        created = await self._requests.submit(person, now, now - self._retry_after)
        if created is not None:
            await self._uow.commit()
            return RequestResult(RequestOutcome.SUBMITTED, created)
        existing = await self._requests.get_by_telegram_id(person.telegram_id)
        assert existing is not None
        outcome = {
            AccessStatus.PENDING: RequestOutcome.PENDING,
            AccessStatus.APPROVED: RequestOutcome.APPROVED,
            AccessStatus.DENIED: RequestOutcome.DENIED,
        }[existing.status]
        return RequestResult(outcome, existing)


class DecideAccess:
    """The owner approves or denies a request; None if it was already decided."""

    def __init__(self, requests: IAccessRequestRepository, uow: IUnitOfWork) -> None:
        self._requests = requests
        self._uow = uow

    async def execute(
        self, telegram_id: int, approve: bool, now: datetime
    ) -> AccessRequestEntity | None:
        status = AccessStatus.APPROVED if approve else AccessStatus.DENIED
        decided = await self._requests.decide(telegram_id, status, now)
        if decided is not None:
            await self._uow.commit()
        return decided
