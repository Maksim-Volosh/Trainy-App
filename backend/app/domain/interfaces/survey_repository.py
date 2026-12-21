from abc import ABC, abstractmethod
from datetime import date, datetime

from app.domain.entities.survey import (
    NewSurveyAnswerEntity,
    SurveyAnswerEntity,
    SurveyTarget,
    SurveyTotals,
    SurveyWait,
)


class ISurveyRepository(ABC):
    """Answers of the bot's survey and what the bot remembers about it for each user."""

    @abstractmethod
    async def list_targets(self) -> list[SurveyTarget]:
        """Users who did not stop the survey."""

    @abstractmethod
    async def claim_touch(self, user_id: int, slot: str, day: date) -> bool:
        """Mark the touch as sent; True for the one caller that got there first."""

    @abstractmethod
    async def stop(self, user_id: int) -> None:
        """The person asked for no more questions."""

    @abstractmethod
    async def set_wait(self, user_id: int, wait: SurveyWait | None) -> None: ...

    @abstractmethod
    async def take_wait(self, user_id: int, now: datetime) -> SurveyWait | None:
        """The question that waits for words, cleared; None if none or it has expired.

        Only one of several callers at the same time gets it.
        """

    @abstractmethod
    async def add_answer(self, answer: NewSurveyAnswerEntity) -> bool:
        """False if the question was answered already (a second tap on the same button)."""

    @abstractmethod
    async def save_text(self, user_id: int, touch: str, question: str, text: str) -> None:
        """The words of the answer; the first ones are kept."""

    @abstractmethod
    async def claim_unsent_texts(self, now: datetime) -> list[SurveyAnswerEntity]:
        """Mark the words the owner has not been told about as told and return them."""

    @abstractmethod
    async def totals(self, excluded: frozenset[int], texts_limit: int) -> SurveyTotals: ...
