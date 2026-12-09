from dataclasses import asdict

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.suggestion import NewSuggestionEntity
from app.domain.interfaces.suggestion_repository import ISuggestionRepository
from app.infrastructure.models import SuggestionModel


class SuggestionRepository(ISuggestionRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add_if_new(self, suggestion: NewSuggestionEntity) -> bool:
        statement = (
            insert(SuggestionModel)
            .values(**asdict(suggestion))
            .on_conflict_do_nothing(constraint="uq_suggestions_same")
            .returning(SuggestionModel.id)
        )
        return await self._session.scalar(statement) is not None
