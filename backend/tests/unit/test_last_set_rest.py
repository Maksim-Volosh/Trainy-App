from datetime import date
from decimal import Decimal

from app.domain.entities.exercise import ExerciseSettingsEntity
from app.domain.entities.preferences import CoachSettingsEntity
from app.domain.services.last_set_rest import extra_seconds, worth_suggesting
from app.engine.sets import dropped_on_last_set
from app.engine.types import Kind, Scheme, Session, SetFact


def session(*reps: int, weight: str = "60") -> Session:
    return Session(
        date(2026, 3, 1), tuple(SetFact(Kind.WORK, Decimal(weight), r, None) for r in reps)
    )


ON = CoachSettingsEntity(last_set_rest=True, last_set_rest_seconds=75)
OFF = CoachSettingsEntity()


def own(value: bool | None) -> ExerciseSettingsEntity:
    return ExerciseSettingsEntity(None, None, None, None, value, range_kept=False)


def test_the_last_set_two_reps_under_each_of_the_two_before_it_is_a_drop() -> None:
    assert dropped_on_last_set(session(12, 12, 10), Scheme.STRAIGHT, 8, 12)
    assert not dropped_on_last_set(session(12, 12, 11), Scheme.STRAIGHT, 8, 12)
    # Under only one of the two is not enough, and two sets say too little.
    assert not dropped_on_last_set(session(12, 9, 10), Scheme.STRAIGHT, 8, 12)
    assert not dropped_on_last_set(session(12, 9), Scheme.STRAIGHT, 8, 12)


def test_the_extra_rest_comes_after_the_set_before_the_last_one() -> None:
    assert [extra_seconds(ON, None, done, 3) for done in (1, 2, 3)] == [0, 75, 0]
    assert extra_seconds(OFF, None, 2, 3) == 0
    assert extra_seconds(ON, None, 2, None) == 0  # no plan, no last set
    # The exercise's own choice wins over the profile in both directions.
    assert extra_seconds(ON, own(False), 2, 3) == 0
    assert extra_seconds(OFF, own(True), 2, 3) == 60


def test_the_suggestion_needs_a_drop_now_and_in_one_of_the_two_workouts_before() -> None:
    now, bad, good = session(12, 12, 9), session(12, 12, 10), session(12, 12, 12)

    def ask(
        coach: CoachSettingsEntity, mine: ExerciseSettingsEntity | None, *before: Session
    ) -> bool:
        return worth_suggesting(coach, mine, 3, 3, now, before, Scheme.STRAIGHT, 8, 12)

    assert ask(OFF, None, good, bad)
    assert not ask(OFF, None, good, good)
    assert not ask(OFF, None, bad, good, good)  # too long ago
    assert not ask(ON, None, bad)  # already on
    assert not ask(OFF, own(False), bad)  # the user has chosen for this exercise
    assert not ask(CoachSettingsEntity(last_set_rest_declined=True), None, bad)
    # Not before the last set is done.
    assert not worth_suggesting(OFF, None, 3, 2, now, (bad,), Scheme.STRAIGHT, 8, 12)
