from datetime import datetime, timedelta

from app.domain.entities.survey import NewSurveyAnswerEntity, SurveyReply, SurveyWait
from app.domain.interfaces.survey_repository import ISurveyRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.user_repository import IUserRepository
from app.domain.services.survey_script import reply_to_choice, reply_to_text


class AnswerSurvey:
    """A button of the survey, or the words that follow "I will write"."""

    def __init__(
        self,
        users: IUserRepository,
        survey: ISurveyRepository,
        uow: IUnitOfWork,
        text_wait: timedelta,
        text_max_length: int,
    ) -> None:
        self._users = users
        self._survey = survey
        self._uow = uow
        self._text_wait = text_wait
        self._text_max_length = text_max_length

    async def choose(
        self, telegram_id: int, touch: str, question: str, choice: str, now: datetime
    ) -> SurveyReply | None:
        """None for a button that is not the script's or was pressed before."""
        user = await self._users.get_by_telegram_id(telegram_id)
        if user is None:
            return None
        reply = reply_to_choice(touch, question, choice, user.language or "ru")
        if reply is None:
            return None
        added = await self._survey.add_answer(
            NewSurveyAnswerEntity(user.id, touch, question, choice, None)
        )
        if not added:
            return None
        if reply.off:
            await self._survey.stop(user.id)
        wait = None
        if reply.waits_for is not None:
            wait = SurveyWait(touch, reply.waits_for, now + self._text_wait)
        await self._survey.set_wait(user.id, wait)
        await self._uow.commit()
        return reply

    async def write(self, telegram_id: int, text: str, now: datetime) -> SurveyReply | None:
        """None when the bot was not waiting for words, or not any more."""
        user = await self._users.get_by_telegram_id(telegram_id)
        if user is None:
            return None
        wait = await self._survey.take_wait(user.id, now)
        words = text.strip()[: self._text_max_length]
        if wait is None or not words:
            await self._uow.commit()
            return None
        reply = reply_to_text(wait.touch, wait.question, user.language or "ru")
        if reply is None:
            await self._uow.commit()
            return None
        await self._survey.save_text(user.id, wait.touch, wait.question, words)
        if reply.waits_for is not None:
            next_wait = SurveyWait(wait.touch, reply.waits_for, now + self._text_wait)
            await self._survey.set_wait(user.id, next_wait)
        await self._uow.commit()
        return reply
