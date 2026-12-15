import logging
from datetime import datetime
from decimal import Decimal

from app.application.use_cases.get_progress import GetProgress
from app.domain.entities.preferences import SummaryTarget
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.messenger import IMessenger
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.muscle_volume import weekly_volume
from app.domain.services.program_norms import ProgramNorms
from app.domain.services.reminder import local_time
from app.domain.services.weekly_summary import (
    build_summary,
    due_summary,
    summary_text,
)
from app.engine.progress import Status

_logger = logging.getLogger(__name__)


class SendSummaries:
    """One pass of the bot worker: the summary of the week for those whose time has come."""

    def __init__(
        self,
        preferences: IPreferencesRepository,
        log: IWorkoutLogRepository,
        exercises: IExerciseRepository,
        progress: GetProgress,
        messenger: IMessenger,
        norms: ProgramNorms,
        uow: IUnitOfWork,
    ) -> None:
        self._preferences = preferences
        self._log = log
        self._exercises = exercises
        self._progress = progress
        self._messenger = messenger
        self._norms = norms
        self._uow = uow

    async def _text(self, target: SummaryTarget, now: datetime) -> str | None:
        workouts = await self._log.list_all(target.user_id)
        start = due_summary(now, target.coach, target.sent_week, workouts)
        if start is None:
            return None
        # Remembered first: a failure to send must not turn into a message every minute.
        if not await self._preferences.claim_summary(target.user_id, start):
            return None
        await self._uow.commit()
        today = local_time(now, target.coach.timezone).date()
        profile = await self._preferences.get_profile(target.user_id)
        exercises = {e.id: e for e in await self._exercises.search(target.user_id, "", None, None)}
        overview = await self._progress.execute(target.user_id, today, "stage")
        week_done = {w.performed_on for w in workouts if start <= w.performed_on <= today}
        # Only the exercises done this week are told about.
        shown = [e for e in overview.exercises if e.after.performed_on in week_done]
        stuck = {Status.SLOW, Status.HOLDING, Status.PLATEAU, Status.DECLINE}
        summary = build_summary(
            workouts,
            start,
            today,
            [e.name for e in shown if e.status == Status.GROWING],
            [e.name for e in shown if e.status in stuck],
            weekly_volume(workouts, exercises, today, Decimal(0)),
            profile.experience,
            target.coach.accents,
            self._norms,
        )
        return summary_text(summary)

    async def execute(self, now: datetime, app_url: str) -> int:
        """Return how many summaries were sent."""
        sent = 0
        for target in await self._preferences.list_summary_targets():
            try:
                text = await self._text(target, now)
                if text is None:
                    continue
                await self._messenger.send_reminder(target.telegram_id, text, app_url)
                sent += 1
            except Exception:
                _logger.warning("Summary for user %s failed", target.user_id, exc_info=True)
        return sent
