"""Finding the working weight of a new exercise: the examples of the specification."""

from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from app.domain.entities.exercise import WeightType as ExerciseWeightType
from app.domain.entities.preferences import CoachSettingsEntity, Experience
from app.domain.services.first_weight import light_start
from app.engine.config import EngineConfig
from app.engine.probe import light_weight, probe
from app.engine.types import Code, Kind, Scheme, SetFact, Target, WeightType

CONFIG = EngineConfig()
TARGET = Target(Scheme.STRAIGHT, 3, 8, 12)


def done(weight: str, reps: int, left: int | None = None, kind: Kind = Kind.WORK) -> SetFact:
    return SetFact(kind, Decimal(weight), reps, left)


@pytest.mark.parametrize(
    ("weight", "step", "compound", "expected"),
    [
        ("20", "5", True, "30"),
        ("30", "5", True, "40"),
        ("5", "2.5", True, "10"),
        ("5", "2.5", False, "7.5"),
    ],
)
def test_an_easy_set_offers_a_heavier_one(
    weight: str, step: str, compound: bool, expected: str
) -> None:
    found = probe((done(weight, 12, 4),), TARGET, Decimal(step), compound, CONFIG)
    assert found.reason is not None
    assert (found.reason.code, found.reason.weight) == (Code.PROBE_UP, Decimal(expected))
    assert found.active
    assert [(p.weight, p.reps) for p in found.planned or ()] == [(Decimal(weight), 8)] * 3


def test_many_reps_without_a_mark_count_as_easy() -> None:
    found = probe((done("20", 14),), TARGET, Decimal(5), True, CONFIG)
    assert found.reason is not None
    assert found.reason.code == Code.PROBE_UP


def test_a_set_with_little_left_ends_the_search() -> None:
    sets = (done("20", 12, 4), done("30", 12, 4), done("40", 10, 2))
    found = probe(sets, TARGET, Decimal(5), True, CONFIG)
    assert found.reason is not None
    assert (found.reason.code, found.reason.weight) == (Code.PROBE_FOUND, Decimal(40))
    assert found.lighter == (0, 1)
    assert [(p.weight, p.reps) for p in found.planned or ()] == [(Decimal(40), 8)] * 3
    assert not found.active


def test_the_count_holds_after_the_light_sets_became_warmups() -> None:
    sets = (done("20", 12, 4, Kind.WARMUP), done("40", 10, 2), done("40", 9, 1))
    found = probe(sets, TARGET, Decimal(5), True, CONFIG)
    assert found.reason is None
    assert len(found.planned or ()) == 2


def test_a_miss_is_an_ordinary_step_back() -> None:
    found = probe((done("20", 6),), TARGET, Decimal(5), True, CONFIG)
    assert found.reason is None
    assert found.active


def test_no_mark_within_the_range_ends_silently() -> None:
    found = probe((done("20", 10),), TARGET, Decimal(5), True, CONFIG)
    assert (found.reason, found.planned, found.lighter, found.active) == (None, None, (), False)


def test_staying_at_the_weight_ends_the_search() -> None:
    sets = (done("20", 12, 4), done("20", 12, 4))
    found = probe(sets, TARGET, Decimal(5), True, CONFIG)
    assert (found.reason, found.planned, found.active) == (None, None, False)


def test_the_light_start_depends_on_what_is_lifted() -> None:
    def light(equipment: str, compound: bool, kind: WeightType = WeightType.TOTAL) -> object:
        return light_weight(equipment, compound, kind, CONFIG)

    assert light("barbell", True) == 20
    assert light("barbell", False) == 10
    assert light("dumbbell", True, WeightType.PER_DUMBBELL) == 5
    assert light("machine", True) == 20
    assert light("cable", False) == 5
    assert light("machine", False) == 5
    assert light("smith", True) == 20
    assert light("bodyweight", True, WeightType.ADDED) == 0
    assert light("machine", True, WeightType.ASSISTED) == -40
    assert light("other", True) is None


def test_a_barbell_starts_at_the_bar_of_the_gym() -> None:
    barbell = MagicMock(equipment="barbell", is_compound=True)
    bar = Decimal("15")
    start = light_start(
        barbell,
        ExerciseWeightType.TOTAL,
        CoachSettingsEntity(bar_weight=bar),
        Experience.BEGINNER,
        CONFIG,
    )
    assert start == bar
