import logging
from datetime import datetime

from app.domain.interfaces.messenger import IMessenger
from app.domain.interfaces.survey_repository import ISurveyRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.survey import SurveyRules, due_touch, local_day
from app.domain.services.survey_script import opening, slot_of

_logger = logging.getLogger(__name__)


class SendSurvey:
    """One pass of the bot worker: the first question of a touch for those whose time has come."""

    def __init__(
        self,
        survey: ISurveyRepository,
        log: IWorkoutLogRepository,
        messenger: IMessenger,
        uow: IUnitOfWork,
        rules: SurveyRules,
    ) -> None:
        self._survey = survey
        self._log = log
        self._messenger = messenger
        self._uow = uow
        self._rules = rules

    async def execute(self, now: datetime, app_url: str) -> int:
        """Return how many questions were sent."""
        sent = 0
        for target in await self._survey.list_targets():
            try:
                # The cheap check first: the workouts are read only at the right time of day.
                if local_day(now, target.coach, target.state, self._rules, target.reminder) is None:
                    continue
                due = due_touch(
                    now,
                    target.coach,
                    target.state,
                    target.reminder,
                    await self._log.list_all(target.user_id),
                    target.last_seen_at,
                    target.created_at,
                    self._rules,
                )
                if due is None:
                    continue
                # Remembered first: a failure to send must not turn into a message every minute.
                if not await self._survey.claim_touch(
                    target.user_id, slot_of(due.touch), due.today
                ):
                    continue
                await self._uow.commit()
                step = opening(due.touch, target.language)
                assert step is not None
                await self._messenger.send_survey(target.telegram_id, step, app_url)
                sent += 1
            except Exception:
                _logger.warning("Survey for user %s failed", target.user_id, exc_info=True)
        return sent
