from datetime import UTC, date, datetime, timedelta
from unittest.mock import MagicMock

from app.domain.entities.preferences import CoachSettingsEntity, ReminderState
from app.domain.entities.survey import SurveyAnswerEntity, SurveyState, SurveyTotals
from app.domain.entities.workout import WorkoutEntity, WorkoutSource
from app.domain.services.survey import DueTouch, SurveyRules, due_touch
from app.domain.services.survey_script import (
    OFF,
    SCRIPTS,
    build_overview,
    opening,
    owner_message,
    reply_to_choice,
    reply_to_text,
)

RULES = SurveyRules(
    start_on=date(2026, 12, 22),
    hour=18,
    window_hours=3,
    days=(1, 7, 21),
    grace_days=3,
    gap_days=5,
    gone_days=10,
    idle_days=3,
)
FIRST = date(2026, 12, 22)  # a Tuesday
COACH = CoachSettingsEntity(timezone="UTC")


def evening(day: date, hour: int = 18) -> datetime:
    return datetime(day.year, day.month, day.day, hour, 30, tzinfo=UTC)


def workout(day: date, source: WorkoutSource = WorkoutSource.EMPTY) -> WorkoutEntity:
    found = MagicMock(spec=WorkoutEntity)
    found.performed_on = day
    found.source = source
    found.exercises = (MagicMock(sets=(1,)),)
    return found


def ask(
    day: date,
    workouts: list[WorkoutEntity] | None = None,
    state: SurveyState | None = None,
    coach: CoachSettingsEntity = COACH,
    reminder: ReminderState | None = None,
    seen: datetime | None = None,
    hour: int = 18,
    created: datetime | None = None,
) -> DueTouch | None:
    return due_touch(
        evening(day, hour),
        coach,
        state or SurveyState(),
        reminder or ReminderState(),
        [workout(FIRST)] if workouts is None else workouts,
        evening(day) if seen is None else seen,
        created or evening(FIRST - timedelta(days=1)),
        RULES,
    )


def touch(due: DueTouch | None) -> str | None:
    return None if due is None else due.touch


def test_the_first_question_comes_the_day_after_the_first_workout() -> None:
    assert touch(ask(FIRST)) is None
    assert touch(ask(FIRST + timedelta(days=1))) == "t1"
    assert touch(ask(FIRST + timedelta(days=1), hour=9)) is None  # too early
    assert touch(ask(FIRST + timedelta(days=1), hour=21)) is None  # after the window


def test_the_hour_is_the_local_one() -> None:
    kyiv = CoachSettingsEntity(timezone="Europe/Kyiv")
    day = FIRST + timedelta(days=1)
    assert touch(ask(day, coach=kyiv, hour=16)) == "t1"  # 16:30 UTC is 18:30 there
    assert touch(ask(day, coach=kyiv, hour=18)) == "t1"  # 20:30 there, in the window
    assert touch(ask(day, coach=kyiv, hour=19)) is None  # 21:30 there


def test_a_late_touch_is_skipped_not_caught_up() -> None:
    assert touch(ask(FIRST + timedelta(days=4))) == "t1"  # three days late: still fine
    assert touch(ask(FIRST + timedelta(days=5))) is None


def test_nothing_is_asked_of_people_who_began_before_the_start() -> None:
    old = [workout(date(2026, 12, 1))]
    assert touch(ask(date(2026, 12, 2), old)) is None
    assert touch(ask(date(2026, 12, 29), old, seen=evening(date(2026, 12, 2)))) is None


def test_an_imported_history_is_not_a_first_workout() -> None:
    imported = workout(date(2026, 1, 1), WorkoutSource.IMPORT)
    assert touch(ask(FIRST + timedelta(days=1), [imported, workout(FIRST)])) == "t1"
    assert touch(ask(FIRST + timedelta(days=1), [imported])) is None


def test_the_day_of_the_weekly_summary_is_skipped() -> None:
    saturday = date(2026, 12, 26)
    first = [workout(saturday)]
    sunday = saturday + timedelta(days=1)
    assert sunday.isoweekday() == COACH.summary_day
    assert touch(ask(sunday, first)) is None
    assert touch(ask(sunday + timedelta(days=1), first)) == "t1"
    no_summary = CoachSettingsEntity(timezone="UTC", weekly_summary=False)
    assert touch(ask(sunday, first, coach=no_summary)) == "t1"


def test_the_day_a_reminder_came_is_skipped() -> None:
    day = FIRST + timedelta(days=1)
    assert touch(ask(day, reminder=ReminderState(sent_on=day))) is None
    assert touch(ask(day, reminder=ReminderState(sent_on=day - timedelta(days=1)))) == "t1"


def test_the_week_touch_depends_on_how_many_times_the_person_trained() -> None:
    week = FIRST + timedelta(days=7)
    done = SurveyState(sent={"t1": FIRST + timedelta(days=1)})
    one = ask(week, state=done)
    two = ask(week, [workout(FIRST), workout(FIRST + timedelta(days=4))], done)
    assert (touch(one), touch(two)) == ("t2b", "t2a")


def test_two_touches_are_at_least_five_days_apart() -> None:
    late = SurveyState(sent={"t1": FIRST + timedelta(days=4)})
    assert touch(ask(FIRST + timedelta(days=7), state=late)) is None  # three days after t1
    assert touch(ask(FIRST + timedelta(days=9), state=late)) == "t2b"


def test_a_touch_is_sent_once() -> None:
    both = SurveyState(sent={"t1": FIRST + timedelta(days=1), "t2": FIRST + timedelta(days=7)})
    assert touch(ask(FIRST + timedelta(days=1), state=SurveyState({"t1": FIRST}))) is None
    assert touch(ask(FIRST + timedelta(days=7), state=both)) is None


def test_the_third_touch_is_for_those_who_still_train() -> None:
    day = FIRST + timedelta(days=21)
    sent = SurveyState(sent={"t1": FIRST + timedelta(days=1), "t2": FIRST + timedelta(days=7)})
    recent = [workout(FIRST), workout(day - timedelta(days=2))]
    assert touch(ask(day, recent, sent)) == "t3"
    # Opens the app but has not trained for three weeks.
    assert touch(ask(day, [workout(FIRST)], sent)) is None


def test_a_person_who_went_quiet_gets_one_question_instead_of_the_rest() -> None:
    day = FIRST + timedelta(days=13)
    seen = evening(FIRST + timedelta(days=2))
    sent = SurveyState(sent={"t1": FIRST + timedelta(days=1)})
    assert touch(ask(day, state=sent, seen=seen)) == "gone"
    # Quiet for five days only: the ordinary touch.
    assert touch(ask(FIRST + timedelta(days=7), state=sent, seen=seen)) == "t2b"
    asked = SurveyState(sent={"t1": FIRST + timedelta(days=1), "gone": day})
    assert touch(ask(day + timedelta(days=8), state=asked, seen=seen)) is None


def test_nothing_without_a_workout_and_nothing_after_stopping() -> None:
    assert touch(ask(FIRST + timedelta(days=1), [])) is None
    assert touch(ask(FIRST + timedelta(days=1), state=SurveyState(off=True))) is None


def test_every_button_fits_into_the_limit_of_telegram() -> None:
    for script in SCRIPTS:
        for language in ("ru", "en"):
            step = opening(script.touch, language)
            assert step is not None
            assert all(len(b.data.encode()) <= 64 for b in step.buttons)
            assert step.buttons[-1].data.endswith(f":{OFF}")


def test_a_button_that_needs_words_waits_for_them_then_goes_on() -> None:
    reply = reply_to_choice("t2a", "q2", "write", "ru")
    assert reply is not None and reply.waits_for == "q2" and not reply.step.buttons
    after = reply_to_text("t2a", "q2", "ru")
    assert after is not None and after.waits_for is None and after.step.text == "Спасибо!"


def test_the_one_phrase_question_waits_for_words_and_can_be_skipped() -> None:
    reply = reply_to_choice("t3", "q1", "very", "en")
    assert reply is not None and reply.waits_for == "q2"
    assert [b.data for b in reply.step.buttons] == ["sv:t3:q2:skip"]
    skipped = reply_to_choice("t3", "q2", "skip", "en")
    assert skipped is not None and skipped.waits_for is None
    assert skipped.step.buttons[0].data.startswith("sv:t3:q3:")
    after_words = reply_to_text("t3", "q2", "en")
    assert after_words is not None and after_words.step.buttons[0].data.startswith("sv:t3:q3:")


def test_stopping_is_offered_on_the_first_question_only() -> None:
    stop = reply_to_choice("t1", "q1", OFF, "ru")
    assert stop is not None and stop.off and not stop.step.buttons
    assert reply_to_choice("t3", "q3", OFF, "ru") is None
    assert reply_to_choice("t1", "q1", "nonsense", "ru") is None
    assert reply_to_choice("nowhere", "q1", "clear", "ru") is None


def test_the_last_message_to_a_person_who_left_has_the_button_that_opens_the_app() -> None:
    reply = reply_to_choice("gone", "q1", "break", "ru")
    assert reply is not None and reply.step.open_app
    assert reply_to_choice("t1", "q1", "clear", "ru") is not None


def test_the_owner_reads_who_said_what_in_russian() -> None:
    answer = SurveyAnswerEntity(
        1, 1, "Саша", "t1", "q1", "confused", "не понял кнопку", datetime(2026, 12, 23, tzinfo=UTC)
    )
    text = owner_message(answer)
    assert "день 1" in text and "от Саша" in text
    assert "Кое-что запутало" in text and "не понял кнопку" in text


def test_the_overview_adds_up_the_problems_from_all_touches() -> None:
    totals = SurveyTotals(
        sent={"t1": 3, "t2": 2},
        answered={"t1": 2, "t2a": 1, "t2b": 1},
        choices=[
            ("t2b", "q1", "no_time", 2),
            ("gone", "q1", "break", 1),
            ("t3", "q3", "trust", 1),
            ("t1", "q1", OFF, 1),
        ],
        off=1,
        started=10,
        texts=[],
    )
    overview = build_overview(totals)
    problems = {p.number: p.count for p in overview.problems}
    assert problems[3] == 3 and problems[4] == 1 and problems[1] == 0
    assert overview.problems[0].number == 3  # the biggest first
    week = overview.touches[2]
    assert (week.sent, week.answered) == (2, 2)
    first = next(q for q in overview.questions if q.touch == "t1")
    assert first.choices[-1].count == 1


def test_someone_who_registered_and_never_trained_is_asked_after_three_days() -> None:
    joined = evening(FIRST)
    assert touch(ask(FIRST + timedelta(days=2), [], created=joined)) is None
    assert touch(ask(FIRST + timedelta(days=3), [], created=joined)) == "t0"
    assert touch(ask(FIRST + timedelta(days=7), [], created=joined)) is None  # too late
    asked = SurveyState(sent={"t0": FIRST + timedelta(days=3)})
    assert touch(ask(FIRST + timedelta(days=3), [], asked, created=joined)) is None
    # Registered before the start of the survey: not asked.
    early = evening(date(2026, 12, 1))
    assert touch(ask(date(2026, 12, 4), [], created=early)) is None


def test_the_question_for_day_one_is_not_asked_after_the_one_for_those_who_never_trained() -> None:
    asked = SurveyState(sent={"t0": FIRST})
    assert touch(ask(FIRST + timedelta(days=1), state=asked)) is None
    assert touch(ask(FIRST + timedelta(days=7), state=asked)) == "t2b"


def test_the_questions_that_matter_ask_for_words_with_their_own_ask() -> None:
    nothing = reply_to_choice("t2a", "q1", "nothing", "ru")
    assert nothing is not None and nothing.waits_for == "q1"
    assert nothing.step.text.startswith("Чего тебе не хватило")
    for touch_, question, choice in (
        ("t2b", "q1", "not_logged"),
        ("t2b", "q1", "awkward"),
        ("gone", "q1", "other_app"),
        ("t0", "q1", "unclear"),
    ):
        reply = reply_to_choice(touch_, question, choice, "en")
        assert reply is not None and reply.waits_for == question


def test_the_overview_gives_the_share_of_those_who_were_very_disappointed() -> None:
    totals = SurveyTotals({}, {}, [("t3", "q1", "very", 2), ("t3", "q1", "nothing", 1)], 0, 12, [])
    ellis = build_overview(totals).ellis
    assert (ellis.very, ellis.nothing, ellis.started) == (2, 1, 12)
