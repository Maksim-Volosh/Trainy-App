from datetime import UTC, date, datetime, timedelta
from unittest.mock import MagicMock

from app.domain.entities.preferences import CoachSettingsEntity, ReminderState
from app.domain.entities.program import Schedule
from app.domain.entities.workout import WorkoutEntity
from app.domain.services.reminder import MAX_IGNORED, Reminder, due_reminder, reminder_text

TODAY = date(2026, 12, 16)  # a Wednesday: isoweekday 3
NOW = datetime(2026, 12, 16, 18, 30, tzinfo=UTC)
COACH = CoachSettingsEntity(reminder=True, reminder_hour=18, timezone="UTC")


def workout(day: date, active: bool = False, sets: bool = True) -> WorkoutEntity:
    found = MagicMock(spec=WorkoutEntity)
    found.performed_on = day
    found.is_active = active
    found.exercises = (MagicMock(sets=(1,) if sets else ()),)
    found.program_day_id = None
    return found


def program(schedule: Schedule, weekdays: tuple[int, ...]) -> MagicMock:
    day = MagicMock()
    day.id = 1
    day.name = "Грудь и спина"
    day.weekdays = weekdays
    found = MagicMock()
    found.schedule = schedule
    found.days = [day]
    found.created_on = TODAY - timedelta(days=30)
    return found


def due(
    coach: CoachSettingsEntity = COACH,
    state: ReminderState | None = None,
    workouts: list[WorkoutEntity] | None = None,
    plan: MagicMock | None = None,
    now: datetime = NOW,
) -> Reminder | None:
    done = [workout(TODAY - timedelta(days=3))] if workouts is None else workouts
    return due_reminder(now, coach, state or ReminderState(), done, plan, [])


def test_reminds_on_a_planned_weekday_by_the_name_of_the_day() -> None:
    reminder = due(plan=program(Schedule.WEEKDAYS, (3,)))
    assert reminder is not None and reminder.day_name == "Грудь и спина"
    assert "Грудь и спина" in reminder_text(reminder)


def test_silent_on_a_day_without_a_workout_in_the_plan() -> None:
    assert due(plan=program(Schedule.WEEKDAYS, (1, 5))) is None


def test_silent_when_off_or_out_of_the_hours() -> None:
    plan = program(Schedule.WEEKDAYS, (3,))
    assert due(CoachSettingsEntity(reminder=False, timezone="UTC"), plan=plan) is None
    assert due(plan=plan, now=NOW.replace(hour=12)) is None
    assert due(plan=plan, now=NOW.replace(hour=21, minute=30)) is None  # after the window


def test_the_hour_is_read_in_the_time_zone_of_the_user() -> None:
    plan = program(Schedule.WEEKDAYS, (3,))
    kyiv = CoachSettingsEntity(reminder=True, reminder_hour=20, timezone="Europe/Kyiv")
    assert due(kyiv, plan=plan) is not None  # 18:30 UTC is 20:30 there
    assert (
        due(CoachSettingsEntity(reminder=True, reminder_hour=20, timezone="UTC"), plan=plan) is None
    )
    # An unknown zone falls back to UTC instead of breaking.
    broken = CoachSettingsEntity(reminder=True, reminder_hour=18, timezone="Nowhere/Land")
    assert due(broken, plan=plan) is not None


def test_once_a_day_and_not_after_a_workout_today() -> None:
    plan = program(Schedule.WEEKDAYS, (3,))
    assert due(state=ReminderState(sent_on=TODAY, streak=1), plan=plan) is None
    assert due(workouts=[workout(TODAY)], plan=plan) is None
    assert due(workouts=[workout(TODAY - timedelta(days=3), active=True)], plan=plan) is None


def test_stops_after_three_ignored_reminders_until_the_user_trains() -> None:
    plan = program(Schedule.WEEKDAYS, (3,))
    tired = ReminderState(sent_on=TODAY - timedelta(days=2), streak=MAX_IGNORED)
    assert due(state=tired, plan=plan) is None
    trained = [workout(TODAY - timedelta(days=1))]
    again = due(state=tired, workouts=trained, plan=plan)
    assert again is not None and again.streak == 1
    second = due(state=ReminderState(TODAY - timedelta(days=1), 1), plan=plan)
    assert second is not None and second.streak == 2


def test_a_cycle_program_reminds_after_a_rest_of_two_days() -> None:
    plan = program(Schedule.ROTATION, ())
    assert due(plan=plan, workouts=[workout(TODAY - timedelta(days=1))]) is None
    assert due(plan=plan, workouts=[workout(TODAY - timedelta(days=2))]) is not None


def test_without_a_program_only_after_three_days_and_never_for_a_newcomer() -> None:
    assert due(workouts=[workout(TODAY - timedelta(days=2))]) is None
    generic = due(workouts=[workout(TODAY - timedelta(days=3))])
    assert generic is not None and generic.day_name is None
    assert "{" not in reminder_text(generic)
    assert due(workouts=[]) is None


def test_the_phrase_changes_from_day_to_day_in_both_languages() -> None:
    days = [Reminder("Push", TODAY + timedelta(days=n), 1) for n in range(6)]
    for language in ("ru", "en"):
        texts = [reminder_text(day, language) for day in days]
        assert len(set(texts)) == 6
        assert all("Push" in text and "{" not in text for text in texts)
