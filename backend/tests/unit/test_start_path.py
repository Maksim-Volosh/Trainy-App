from dataclasses import replace
from datetime import date, timedelta

from app.domain.entities.preferences import Experience
from app.domain.entities.start_path import (
    IconState,
    Milestone,
    PathFacts,
    PathState,
    StartPath,
    StepId,
    StepState,
)
from app.domain.services.start_path import build_path, visible

REVIEW = 6
NEWCOMER = PathFacts(
    onboarded=True,
    experience=Experience.BEGINNER,
    has_body_weight=False,
    has_program=False,
    imported_workouts=0,
    own_workouts=0,
    lessons_read=0,
    reminder_on=False,
    best_exercise_workouts=0,
    review_ready=False,
)


def path(
    facts: PathFacts = NEWCOMER, state: PathState | None = None, first: bool = False
) -> StartPath:
    return build_path(facts, state or PathState(seen=("hello",)), REVIEW, first)


def states(found: StartPath) -> dict[str, StepState]:
    return {s.id.value: s.state for s in found.steps}


def test_a_beginner_starts_with_the_program_and_the_hello_is_already_done() -> None:
    found = path()
    assert found.next_id == StepId.PROGRAM
    assert states(found)["hello"] == StepState.DONE and found.done == 1 and found.total == 10
    # What makes sense only after a workout waits for it.
    assert states(found)["article"] == StepState.AHEAD


def test_someone_experienced_is_first_asked_for_the_history() -> None:
    found = path(replace(NEWCOMER, experience=Experience.ONE_TO_THREE))
    assert found.next_id == StepId.HISTORY


def test_an_imported_history_ticks_several_steps_and_the_review_at_once() -> None:
    facts = replace(
        NEWCOMER,
        experience=Experience.OVER_THREE,
        has_body_weight=True,
        imported_workouts=40,
        best_exercise_workouts=20,
        review_ready=True,
    )
    found = path(facts)
    done = {k for k, v in states(found).items() if v == StepState.DONE}
    assert done == {"hello", "profile", "history", "review"}
    assert found.next_id == StepId.PROGRAM
    assert found.workouts_to_review == 0


def test_saying_that_one_starts_from_zero_is_a_done_history() -> None:
    found = path(state=PathState(history_none=True))
    assert states(found)["history"] == StepState.DONE


def test_the_first_workout_opens_the_steps_after_it() -> None:
    facts = replace(NEWCOMER, has_program=True, own_workouts=1, best_exercise_workouts=1)
    found = path(facts)
    assert found.next_id == StepId.ARTICLE
    assert states(found)["first_workout"] == StepState.DONE
    assert found.workouts_to_review == REVIEW - 1


def test_a_skipped_step_is_passed_for_the_milestone_but_not_counted() -> None:
    facts = replace(
        NEWCOMER, has_program=True, experience=Experience.BEGINNER, has_body_weight=True
    )
    state = PathState(seen=("hello",), skipped=("history", "icon"))
    found = path(facts, state)
    assert states(found)["icon"] == StepState.SKIPPED
    assert Milestone.BASE in found.milestones_done
    assert found.done == 3  # hello, profile, program
    assert found.celebrate == Milestone.BASE


def test_a_step_done_while_it_was_skipped_counts_as_done() -> None:
    found = path(replace(NEWCOMER, has_program=True), PathState(skipped=("program",)))
    assert states(found)["program"] == StepState.DONE


def test_the_icon_is_left_out_where_the_phone_cannot_do_it() -> None:
    found = path(state=PathState(icon=IconState.UNSUPPORTED))
    assert "icon" not in states(found) and found.total == 9
    added = path(state=PathState(icon=IconState.ADDED))
    assert states(added)["icon"] == StepState.DONE


def test_the_first_view_tells_nothing_as_news_and_marks_the_start() -> None:
    facts = replace(NEWCOMER, has_program=True)
    found = path(facts, PathState(), first=True)
    assert found.intro and found.news == () and found.celebrate is None
    later = path(facts, PathState(seen=("hello",)))
    assert later.news == (StepId.PROGRAM,) and not later.intro


def test_everything_done_and_nothing_left_is_a_finished_path() -> None:
    facts = replace(
        NEWCOMER,
        experience=Experience.BEGINNER,
        has_body_weight=True,
        has_program=True,
        own_workouts=6,
        lessons_read=1,
        reminder_on=True,
        best_exercise_workouts=6,
        review_ready=True,
    )
    state = PathState(history_none=True, icon=IconState.ADDED)
    found = path(facts, state)
    assert found.finished and found.next_id is None and found.done == found.total


def test_when_only_the_waiting_is_left_no_step_is_next() -> None:
    facts = replace(
        NEWCOMER,
        has_body_weight=True,
        has_program=True,
        own_workouts=2,
        lessons_read=1,
        reminder_on=True,
        best_exercise_workouts=2,
    )
    found = path(facts, PathState(history_none=True, icon=IconState.ADDED))
    assert found.next_id is None and not found.finished
    assert found.workouts_to_review == REVIEW - 2


def test_the_card_fades_after_a_month_and_a_week_after_the_finish() -> None:
    day = date(2026, 12, 22)
    assert visible(PathState(first_seen_on=day), day + timedelta(days=30))
    assert not visible(PathState(first_seen_on=day), day + timedelta(days=31))
    assert not visible(PathState(first_seen_on=day, hidden=True), day)
    done = PathState(first_seen_on=day, finished_on=day)
    assert visible(done, day + timedelta(days=7)) and not visible(done, day + timedelta(days=8))
