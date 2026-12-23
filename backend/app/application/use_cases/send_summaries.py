import logging
from datetime import datetime

from app.application.use_cases.get_progress import ExerciseProgress, GetProgress
from app.domain.entities.preferences import SummaryTarget
from app.domain.interfaces.messenger import IMessenger
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.program_norms import ProgramNorms
from app.domain.services.reminder import local_time
from app.domain.services.weekly_summary import (
    build_summary,
    due_summary,
    summary_text,
)
from app.engine.progress import Status
from app.engine.trend import RepsDirection

REPS_MARK = {"ru": " (повторы)", "en": " (reps)"}
_logger = logging.getLogger(__name__)


def _grows_by_reps(row: ExerciseProgress) -> bool:
    return (
        row.reps_trend is not None
        and row.reps_trend.direction == RepsDirection.UP
        and row.status in (Status.HOLDING, Status.PLATEAU)
    )


class SendSummaries:
    """One pass of the bot worker: the summary of the week for those whose time has come."""

    def __init__(
        self,
        preferences: IPreferencesRepository,
        log: IWorkoutLogRepository,
        progress: GetProgress,
        messenger: IMessenger,
        norms: ProgramNorms,
        uow: IUnitOfWork,
    ) -> None:
        self._preferences = preferences
        self._log = log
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
        overview = await self._progress.execute(target.user_id, today, "stage")
        week_done = {w.performed_on for w in workouts if start <= w.performed_on <= today}
        # Only the exercises done this week are told about.
        shown = [e for e in overview.exercises if e.after.performed_on in week_done]

        def names(*statuses: Status) -> list[str]:
            return [
                # Growth seen only in the repetitions is named as such.
                e.name + (REPS_MARK[target.language] if _grows_by_reps(e) else "")
                for e in shown
                if (Status.GROWING if _grows_by_reps(e) else e.shown_status) in statuses
            ]

        summary = build_summary(
            workouts,
            start,
            today,
            names(Status.GROWING, Status.SLOW),  # slow growth is growth too
            names(Status.HOLDING),
            names(Status.PLATEAU, Status.DECLINE),
            # The line about muscles is off for now: it would judge by norms.
            [],
            profile.experience,
            target.coach.accents,
            self._norms,
        )
        return summary_text(summary, target.language)

    async def execute(self, now: datetime, app_url: str, language: str) -> int:
        """Return how many summaries were sent to those who use this language.

        The scope of the pass speaks the same language, so the names of the exercises match.
        """
        sent = 0
        for target in await self._preferences.list_summary_targets():
            if target.language != language:
                continue
            try:
                text = await self._text(target, now)
                if text is None:
                    continue
                await self._messenger.send_reminder(
                    target.telegram_id, text, app_url, target.language, html=True
                )
                sent += 1
            except Exception:
                _logger.warning("Summary for user %s failed", target.user_id, exc_info=True)
        return sent
