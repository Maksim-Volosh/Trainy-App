"""Whether the bot should remind a user about a workout now, and with which words."""

from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.domain.entities.plan import PlanChangeEntity
from app.domain.entities.preferences import CoachSettingsEntity, ReminderState
from app.domain.entities.program import ProgramEntity, Schedule
from app.domain.entities.workout import WorkoutEntity
from app.domain.services.bot_texts import REMINDER_AWAY, REMINDER_DAY, pick
from app.domain.services.next_day import next_day
from app.domain.services.schedule import planned_workouts

# After this many reminders in a row with no workout the bot is quiet until the user trains.
MAX_IGNORED = 3
# A reminder is sent in this many hours from the chosen one; later it would be out of place.
WINDOW_HOURS = 3
# Without a fixed weekday a reminder comes after this many days with no workout.
REST_DAYS = 2
NO_PROGRAM_DAYS = 3


@dataclass(frozen=True)
class Reminder:
    day_name: str | None  # of the planned day, if there is one
    today: date  # the local day, to remember
    streak: int  # reminders in a row, this one included


def local_time(now: datetime, name: str | None) -> datetime:
    try:
        return now.astimezone(ZoneInfo(name or "UTC"))
    except ZoneInfoNotFoundError, ValueError:
        return now.astimezone(ZoneInfo("UTC"))


def due_reminder(
    now: datetime,
    coach: CoachSettingsEntity,
    state: ReminderState,
    workouts: list[WorkoutEntity],
    program: ProgramEntity | None,
    changes: list[PlanChangeEntity],
) -> Reminder | None:
    """workouts is oldest first."""
    if not coach.reminder:
        return None
    local = local_time(now, coach.timezone)
    today = local.date()
    if not coach.reminder_hour <= local.hour < min(24, coach.reminder_hour + WINDOW_HOURS):
        return None
    if state.sent_on == today:
        return None
    if any(w.performed_on == today or w.is_active for w in workouts):
        return None
    done = [w.performed_on for w in workouts if any(i.sets for i in w.exercises)]
    if not done:
        return None  # nothing to remind about for a user who has never trained
    streak = state.streak
    if state.sent_on is not None and any(day > state.sent_on for day in done):
        streak = 0
    if streak >= MAX_IGNORED:
        return None
    away = (today - done[-1]).days
    name: str | None = None
    if program is not None and program.schedule == Schedule.WEEKDAYS:
        planned = planned_workouts(program, changes, today, today)
        if not planned:
            return None
        name = planned[0].day_name
    elif program is not None:
        if away < REST_DAYS:
            return None
        day = next_day(program, workouts, today, changes)
        name = None if day is None else day.name
    elif away < NO_PROGRAM_DAYS:
        return None
    return Reminder(name, today, streak + 1)


def reminder_text(reminder: Reminder, language: str = "ru") -> str:
    phrases = pick(REMINDER_DAY if reminder.day_name else REMINDER_AWAY, language)
    phrase = phrases[reminder.today.toordinal() % len(phrases)]
    return phrase.format(name=reminder.day_name)
