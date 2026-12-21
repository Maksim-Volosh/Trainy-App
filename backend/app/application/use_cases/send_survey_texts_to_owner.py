import logging
from datetime import datetime

from app.domain.interfaces.messenger import IMessenger
from app.domain.interfaces.survey_repository import ISurveyRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.services.survey_script import owner_message

_logger = logging.getLogger(__name__)


class SendSurveyTextsToOwner:
    """One pass of the bot worker: the words people wrote in the survey go to the admins."""

    def __init__(
        self,
        survey: ISurveyRepository,
        messenger: IMessenger,
        uow: IUnitOfWork,
        admin_telegram_ids: frozenset[int],
    ) -> None:
        self._survey = survey
        self._messenger = messenger
        self._uow = uow
        self._admin_telegram_ids = admin_telegram_ids

    async def execute(self, now: datetime) -> int:
        """Return how many answers were claimed."""
        if not self._admin_telegram_ids:
            return 0
        # Claimed first: a failure to send must not repeat the message every minute.
        answers = await self._survey.claim_unsent_texts(now)
        await self._uow.commit()
        for answer in answers:
            for telegram_id in sorted(self._admin_telegram_ids):
                try:
                    await self._messenger.send_reminder(telegram_id, owner_message(answer), "")
                except Exception:
                    _logger.warning("Survey answer %s was not sent", answer.id, exc_info=True)
        return len(answers)
