"""What the user says about the day and about the workout changes the suggestion."""

from datetime import date, timedelta
from decimal import Decimal

from app.engine.config import EngineConfig
from app.engine.suggest import suggest
from app.engine.types import (
    Choice,
    Code,
    Facts,
    Kind,
    Scheme,
    Session,
    SetFact,
    Suggestion,
    Target,
)

TODAY = date(2026, 3, 31)


def run(*reps: int, felt_easier: bool = False, readiness_low: bool = False) -> Suggestion:
    sets = tuple(SetFact(Kind.WORK, Decimal(60), done) for done in reps)
    facts = Facts(
        (Session(TODAY - timedelta(days=3), sets),),
        Target(Scheme.STRAIGHT, 3, 8, 12),
        Decimal("2.5"),
        TODAY,
        felt_easier_last=felt_easier,
        readiness_low=readiness_low,
    )
    return suggest(facts, EngineConfig())


def test_an_easier_workout_makes_the_bold_jump_the_suggestion() -> None:
    usual = run(18, 17, 16)
    (bold,) = usual.options
    answered = run(18, 17, 16, felt_easier=True)

    assert (usual.weight, bold.weight) == (Decimal("62.5"), Decimal(65))
    assert answered.weight == bold.weight
    assert answered.main == Code.BOLD_BY_ANSWER
    assert [(o.choice, o.weight) for o in answered.options] == [(Choice.CAREFUL, usual.weight)]


def test_the_answer_changes_nothing_without_a_bold_jump() -> None:
    assert run(12, 12, 12, felt_easier=True) == run(12, 12, 12)


def test_feeling_so_so_cancels_the_increase() -> None:
    made = run(12, 12, 12, readiness_low=True)

    assert made.weight == 60
    assert made.main == Code.READINESS_HOLD
    assert made.would_be is not None and made.would_be > 60
