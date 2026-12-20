from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.interfaces.event_repository import IEventRepository
from app.infrastructure.models import EventModel


class EventRepository(IEventRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, user_id: int, name: str, detail: str | None) -> None:
        self._session.add(EventModel(user_id=user_id, name=name, detail=detail))
        await self._session.flush()
