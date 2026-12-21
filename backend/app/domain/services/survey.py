"""Whether the bot should ask a user a question of its survey now, and which one."""

from dataclasses import dataclass
from datetime import date, datetime

from app.domain.entities.preferences import CoachSettingsEntity, ReminderState
from app.domain.entities.survey import SurveyState
from app.domain.entities.workout import WorkoutEntity, WorkoutSource
from app.domain.services.reminder import local_time


@dataclass(frozen=True)
class SurveyRules:
    start_on: date  # only people whose first workout is on or after this day are asked
    hour: int  # local hour from which a question may be sent
    window_hours: int
    days: tuple[int, int, int]  # after the first workout: the day after, a week, three weeks
    grace_days: int  # a touch later than this is skipped: nothing is caught up
    gap_days: int  # between two touches
    gone_days: int  # without opening the app, a person counts as gone
    idle_days: int  # after registering with no workout, the person is asked what stopped them


@dataclass(frozen=True)
class DueTouch:
    touch: str
    today: date  # the local day, to remember


def local_day(
    now: datetime,
    coach: CoachSettingsEntity,
    state: SurveyState,
    rules: SurveyRules,
    reminder: ReminderState,
) -> date | None:
    """The local day if a question may be sent now at all; None if it is not the time.

    Cheap on purpose: the worker looks at everyone every minute and loads the workouts
    of those who pass this check only.
    """
    if state.off or "gone" in state.sent:
        return None
    local = local_time(now, coach.timezone)
    if not rules.hour <= local.hour < min(24, rules.hour + rules.window_hours):
        return None
    today = local.date()
    # Not on the day of the weekly summary and not on a day a reminder came: tomorrow.
    if coach.weekly_summary and local.isoweekday() == coach.summary_day:
        return None
    if reminder.sent_on == today:
        return None
    if state.sent and (today - max(state.sent.values())).days < rules.gap_days:
        return None
    return today


def _due_in_days(first: date, today: date, day: int, rules: SurveyRules) -> bool:
    late = (today - first).days - day
    return 0 <= late <= rules.grace_days


def due_touch(
    now: datetime,
    coach: CoachSettingsEntity,
    state: SurveyState,
    reminder: ReminderState,
    workouts: list[WorkoutEntity],
    last_seen_at: datetime | None,
    created_at: datetime,
    rules: SurveyRules,
) -> DueTouch | None:
    """workouts is oldest first."""
    today = local_day(now, coach, state, rules, reminder)
    if today is None:
        return None
    # A history imported from a file is not a workout done in the app.
    done = [
        w.performed_on
        for w in workouts
        if w.source != WorkoutSource.IMPORT and any(i.sets for i in w.exercises)
    ]
    if not done:
        # Registered, never trained: the question comes instead of the one for day one.
        registered = created_at.date()
        if (
            "t0" not in state.sent
            and registered >= rules.start_on
            and _due_in_days(registered, today, rules.idle_days, rules)
        ):
            return DueTouch("t0", today)
        return None
    if done[0] < rules.start_on:
        return None
    first, last = done[0], done[-1]
    seen = last_seen_at.date() if last_seen_at is not None else last
    if (today - max(seen, last)).days > rules.gone_days:
        return DueTouch("gone", today)
    still_training = (today - last).days <= rules.gone_days
    if (
        "t0" not in state.sent
        and "t1" not in state.sent
        and _due_in_days(first, today, rules.days[0], rules)
    ):
        return DueTouch("t1", today)
    if "t2" not in state.sent and _due_in_days(first, today, rules.days[1], rules):
        return DueTouch("t2a" if len(done) >= 2 else "t2b", today)
    if (
        "t3" not in state.sent
        and still_training
        and _due_in_days(first, today, rules.days[2], rules)
    ):
        return DueTouch("t3", today)
    return None
