from app.domain.interfaces.access_request_repository import IAccessRequestRepository


class AccessPolicy:
    """Who may use the app: the owner's list from the settings, and those the owner approved."""

    def __init__(
        self, requests: IAccessRequestRepository, allowed_telegram_ids: frozenset[int]
    ) -> None:
        self._requests = requests
        self._allowed_telegram_ids = allowed_telegram_ids

    async def is_allowed(self, telegram_id: int) -> bool:
        if telegram_id in self._allowed_telegram_ids:
            return True
        return await self._requests.is_approved(telegram_id)
