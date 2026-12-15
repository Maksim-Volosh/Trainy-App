from datetime import UTC, datetime

from app.domain.exceptions import ConsentNotCompleteError
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.user_repository import IUserRepository
from app.domain.services.consent import CONSENT_ITEMS, CONSENT_VERSION


class AcceptConsent:
    """Remember that the user agreed to the current documents, item by item."""

    def __init__(self, users: IUserRepository, uow: IUnitOfWork) -> None:
        self._users = users
        self._uow = uow

    async def execute(self, user_id: int, version: str, agreed: dict[str, bool]) -> None:
        if version != CONSENT_VERSION or not all(
            agreed.get(item) is True for item in CONSENT_ITEMS
        ):
            raise ConsentNotCompleteError
        await self._users.save_consent(user_id, version, datetime.now(UTC), list(CONSENT_ITEMS))
        await self._uow.commit()
