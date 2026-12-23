from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from unittest.mock import MagicMock

from app.domain.entities.exercise import Muscle, MuscleGroup
from app.domain.entities.preferences import CoachSettingsEntity, Experience
from app.domain.entities.workout import WorkoutEntity
from app.domain.services.muscle_volume import MuscleVolume
from app.domain.services.program_norms import ProgramNorms
from app.domain.services.reminder import Reminder, reminder_text
from app.domain.services.weekly_summary import (
    WeekSummary,
    build_summary,
    due_summary,
    summary_text,
    week_start,
)

SUNDAY = date(2026, 12, 13)
EVENING = datetime(2026, 12, 13, 19, 30, tzinfo=UTC)
COACH = CoachSettingsEntity(timezone="UTC")


def workout(day: date, minutes: int | None = 50, light: bool = False) -> WorkoutEntity:
    found = MagicMock(spec=WorkoutEntity)
    found.performed_on = day
    found.light_week = light
    found.exercises = (MagicMock(sets=(1,)),)
    start = datetime(day.year, day.month, day.day, 18, tzinfo=UTC)
    found.started_at = start if minutes else None
    found.finished_at = start + timedelta(minutes=minutes) if minutes else None
    return found


def volume(muscle: Muscle, sets: int) -> MuscleVolume:
    return MuscleVolume(muscle, Decimal(sets), {})


def test_due_on_the_chosen_weekday_and_hour_once_a_week() -> None:
    week = [workout(SUNDAY - timedelta(days=3))]
    assert due_summary(EVENING, COACH, None, week) == week_start(SUNDAY)
    assert due_summary(EVENING, COACH, week_start(SUNDAY), week) is None  # already sent
    assert due_summary(EVENING.replace(hour=12), COACH, None, week) is None  # too early
    assert due_summary(EVENING.replace(hour=23), COACH, None, week) is None  # after the window
    assert due_summary(EVENING - timedelta(days=1), COACH, None, week) is None  # not Sunday


def test_silent_when_off_or_without_a_workout_that_week() -> None:
    week = [workout(SUNDAY - timedelta(days=3))]
    off = CoachSettingsEntity(weekly_summary=False, timezone="UTC")
    assert due_summary(EVENING, off, None, week) is None
    assert due_summary(EVENING, COACH, None, [workout(SUNDAY - timedelta(days=9))]) is None
    assert due_summary(EVENING, COACH, None, []) is None


def test_the_hour_is_read_in_the_zone_of_the_user() -> None:
    week = [workout(SUNDAY - timedelta(days=3))]
    kyiv = CoachSettingsEntity(timezone="Europe/Kyiv", summary_hour=19)
    # 17:30 UTC is 19:30 in Kyiv in winter.
    assert due_summary(EVENING.replace(hour=17), kyiv, None, week) == week_start(SUNDAY)
    assert due_summary(EVENING, kyiv, None, week) is not None  # 21:30 still in the window


def test_the_week_has_workouts_minutes_and_muscles_by_the_norms() -> None:
    summary = build_summary(
        [workout(SUNDAY - timedelta(days=5)), workout(SUNDAY - timedelta(days=2), 70)],
        week_start(SUNDAY),
        SUNDAY,
        ["Жим лёжа"],
        ["Присед"],
        ["Тяга"],
        [
            volume(Muscle.CHEST, 8),
            volume(Muscle.ABS, 2),
            volume(Muscle.BICEPS, 11),
            volume(Muscle.ADDUCTORS, 0),
        ],
        Experience.ONE_TO_THREE,
        (),
        ProgramNorms(),
    )
    assert (summary.workouts, summary.minutes) == (2, 120)
    assert summary.enough == (Muscle.CHEST,)
    assert summary.low == (Muscle.ABS,)
    assert summary.high == (Muscle.BICEPS,)
    text = summary_text(summary)
    assert "🏋️ 2 тренировки\n⏱ 2 ч 0 мин\n\n" in text
    assert "🟢 <b>Растёт</b>\n• Жим лёжа\n\n" in text
    assert "🟡 <b>Держится</b>\n• Присед\n\n" in text
    assert "🔍 <b>Нужно внимание</b>\n• Тяга\n\n" in text
    assert (
        "в норме: грудь" in text and "пока маловато: пресс" in text and "многовато: бицепс" in text
    )


def test_a_priority_group_may_have_up_to_twelve() -> None:
    summary = build_summary(
        [workout(SUNDAY)],
        week_start(SUNDAY),
        SUNDAY,
        [],
        [],
        [],
        [volume(Muscle.CHEST, 11)],
        Experience.ONE_TO_THREE,
        (MuscleGroup.CHEST,),
        ProgramNorms(),
    )
    assert summary.enough == (Muscle.CHEST,) and not summary.high


def test_a_long_list_is_cut_to_five_names() -> None:
    summary = build_summary(
        [workout(SUNDAY)],
        week_start(SUNDAY),
        SUNDAY,
        ["А", "Б", "В", "Г", "Д", "Е", "Ё"],
        [],
        [],
        [],
        None,
        (),
        ProgramNorms(),
    )
    assert "• Г\n• Д\nи ещё 2\n" in summary_text(summary)


def test_the_number_of_workouts_agrees_with_its_word() -> None:
    def said(count: int, language: str = "ru") -> str:
        return summary_text(WeekSummary(count, 0, (), (), (), (), (), ()), language)

    for count, word in (
        (1, "тренировка"),
        (3, "тренировки"),
        (5, "тренировок"),
        (11, "тренировок"),
    ):
        assert f"🏋️ {count} {word}\n" in said(count)
    assert "🏋️ 1 workout\n" in said(1, "en") and "🏋️ 2 workouts\n" in said(2, "en")


def test_a_name_with_marks_does_not_break_the_message() -> None:
    summary = WeekSummary(1, 0, ("Жим <узкий> & быстрый",), (), (), (), (), ())
    assert "• Жим &lt;узкий&gt; &amp; быстрый" in summary_text(summary)


def test_the_summary_and_the_reminder_speak_english() -> None:
    summary = WeekSummary(3, 135, ("A", "B"), ("E",), (), (Muscle.CHEST,), (), (Muscle.ABS,))
    assert summary_text(summary, "en").split("\n\n") == [
        "📅 <b>Your week</b>",
        "🏋️ 3 workouts\n⏱ 2 h 15 min",
        "🟢 <b>Growing</b>\n• A\n• B",
        "🟡 <b>Holding</b>\n• E",
        "💪 <b>Muscles</b>\nenough: chest\na lot: abs",
        "Another week in the bank. Rest well 💙",
    ]
    assert reminder_text(Reminder("Push", date(2026, 1, 5), 1), "en").count("Push") == 1


def test_a_light_week_is_said_to_be_meant() -> None:
    light = workout(SUNDAY, light=True)
    norms = MagicMock(spec=ProgramNorms)
    norms.minimum.return_value = 4
    week = build_summary(
        [light], week_start(SUNDAY), SUNDAY, [], [], [], [], Experience.BEGINNER, (), norms
    )
    assert "Лёгкая неделя" in summary_text(week)
