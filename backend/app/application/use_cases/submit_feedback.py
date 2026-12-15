from app.domain.entities.feedback import FeedbackKind, NewFeedbackEntity
from app.domain.exceptions import EmptyFeedbackError, FeedbackTooLongError
from app.domain.interfaces.feedback_repository import IFeedbackRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork


class SubmitFeedback:
    """Keep what a user wrote; the bot passes it on to the owner."""

    def __init__(self, feedback: IFeedbackRepository, uow: IUnitOfWork, max_length: int) -> None:
        self._feedback = feedback
        self._uow = uow
        self._max_length = max_length

    async def execute(self, user_id: int, kind: FeedbackKind, text: str, app_version: str) -> None:
        text = text.strip()
        if not text:
            raise EmptyFeedbackError
        if len(text) > self._max_length:
            raise FeedbackTooLongError
        await self._feedback.create(NewFeedbackEntity(user_id, kind, text, app_version[:32]))
        await self._uow.commit()
