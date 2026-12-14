from decimal import Decimal

from app.domain.entities.exercise import WeightType
from app.domain.entities.preferences import Area
from app.domain.services.areas import caution_note, in_zone
from app.engine.config import EngineConfig
from app.engine.plan import lighter_weight
from app.engine.types import WeightType as EngineWeightType


def zone(area: Area, movement: str, slug: str | None = None, equipment: str = "barbell") -> bool:
    return in_zone(area, slug, movement, equipment)


def test_zones_follow_the_table() -> None:
    assert zone(Area.SHOULDER, "vertical_press")
    assert zone(Area.SHOULDER, "raise")
    assert zone(Area.SHOULDER, "horizontal_press", "dips-chest")
    assert not zone(Area.SHOULDER, "horizontal_press", "bench-press")
    assert zone(Area.ELBOW, "elbow_extension")
    assert zone(Area.KNEE, "leg_isolation", "leg-extension")
    assert not zone(Area.KNEE, "leg_isolation", "lying-leg-curl")
    assert zone(Area.BACK, "hip_hinge")
    assert zone(Area.BACK, "squat", "squat", "barbell")
    assert not zone(Area.BACK, "squat", "leg-press", "machine")
    assert zone(Area.BACK, "horizontal_pull", "pendlay-row")
    assert zone(Area.OTHER, "abs")


def test_caution_notes_are_only_about_the_shoulder() -> None:
    assert caution_note("db-lateral-raise", "raise", "dumbbell") == "raise"
    assert caution_note("upright-row", "raise", "barbell") == "upright_row"
    assert caution_note("bench-press", "horizontal_press", "barbell") == "bench"
    assert caution_note("ohp", "vertical_press", "barbell") == "overhead"
    assert caution_note("dips-chest", "horizontal_press", "bodyweight") == "overhead"
    assert caution_note("squat", "squat", "barbell") is None


def test_a_lighter_weight_is_a_fifth_less_rounded_up_to_the_step() -> None:
    config = EngineConfig()

    def lighter(weight: str, step: str, kind: str = "total") -> Decimal | None:
        return lighter_weight(Decimal(weight), Decimal(step), EngineWeightType(kind), config)

    assert lighter("60", "2.5") == Decimal("50")
    assert lighter("42.5", "2.5") == Decimal("35")
    assert lighter("8", "2.5") == Decimal("7.5")
    # Rounding up must not give the same weight back.
    assert lighter("10", "10", "added") == Decimal("0")
    # The bar of a step is the least; there is nothing lighter.
    assert lighter("2.5", "2.5") is None
    # More help is easier.
    assert lighter("-20", "5", WeightType.ASSISTED.value) == Decimal("-25")


def test_no_energy_takes_a_tenth_off() -> None:
    config = EngineConfig()
    share = config.tired_lighter
    kind = EngineWeightType("total")
    assert lighter_weight(Decimal(60), Decimal("2.5"), kind, config, share) == Decimal("55")
    # Less than a step still gives one step.
    assert lighter_weight(Decimal(10), Decimal(5), kind, config, share) == Decimal(5)
