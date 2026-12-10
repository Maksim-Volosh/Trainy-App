from dataclasses import asdict

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.suggestion import NewSuggestionEntity
from app.domain.interfaces.suggestion_repository import ISuggestionRepository
from app.infrastructure.models import SuggestionModel


class SuggestionRepository(ISuggestionRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add_if_new(self, suggestion: NewSuggestionEntity) -> tuple[int, bool]:
        statement = (
            insert(SuggestionModel)
            .values(**asdict(suggestion))
            .on_conflict_do_nothing(constraint="uq_suggestions_same")
            .returning(SuggestionModel.id)
        )
        added = await self._session.scalar(statement)
        if added is not None:
            return added, True
        existing = select(SuggestionModel.id).where(
            SuggestionModel.user_id == suggestion.user_id,
            SuggestionModel.exercise_id == suggestion.exercise_id,
            SuggestionModel.key == suggestion.key,
        )
        return (await self._session.scalars(existing)).one(), False

    async def set_outcome(self, suggestion_id: int, workout_id: int, outcome: str) -> None:
        await self._session.execute(
            update(SuggestionModel)
            .where(SuggestionModel.id == suggestion_id)
            .values(workout_id=workout_id, outcome=outcome)
        )
