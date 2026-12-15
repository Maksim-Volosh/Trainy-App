from decimal import Decimal

from app.domain.entities.exercise import WeightType
from app.domain.entities.preferences import Area
from app.domain.services.areas import caution_note, in_zone, order_replacements
from app.engine.config import EngineConfig
from app.engine.plan import lighter_weight
from app.engine.types import WeightType as EngineWeightType
from tests.unit.library import ENTITIES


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


def test_caution_notes_follow_the_watched_area() -> None:
    shoulder = Area.SHOULDER
    assert caution_note(shoulder, "db-lateral-raise", "raise", "dumbbell") == "raise"
    assert caution_note(shoulder, "upright-row", "raise", "barbell") == "upright_row"
    assert caution_note(shoulder, "bench-press", "horizontal_press", "barbell") == "bench"
    assert caution_note(shoulder, "ohp", "vertical_press", "barbell") == "overhead"
    assert caution_note(shoulder, "dips-chest", "horizontal_press", "bodyweight") == "overhead"
    assert caution_note(shoulder, "squat", "squat", "barbell") is None
    assert caution_note(Area.KNEE, "squat", "squat", "barbell") == "knee_squat"
    assert caution_note(Area.KNEE, "leg-extension", "leg_isolation", "machine") == "knee_extension"
    assert caution_note(Area.KNEE, "bench-press", "horizontal_press", "barbell") is None
    assert caution_note(Area.ELBOW, "barbell-curl", "elbow_flexion", "barbell") == "elbow_curl"
    assert (
        caution_note(Area.ELBOW, "rope-pushdown", "elbow_extension", "cable") == "elbow_extension"
    )
    assert caution_note(Area.WRIST, "barbell-curl", "elbow_flexion", "barbell") == "wrist_curl"
    assert caution_note(Area.WRIST, "bench-press", "horizontal_press", "barbell") == "wrist_press"
    assert caution_note(Area.WRIST, "db-curl", "elbow_flexion", "dumbbell") is None
    assert caution_note(Area.BACK, "deadlift", "hip_hinge", "barbell") == "back_hinge"
    assert caution_note(Area.BACK, "barbell-row", "horizontal_pull", "barbell") == "back_row"
    assert caution_note(Area.BACK, "squat", "squat", "barbell") == "back_squat"
    assert caution_note(Area.OTHER, "squat", "squat", "barbell") is None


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


def test_replacements_leave_out_what_loads_an_excluded_area() -> None:
    current = ENTITIES["squat"]
    candidates = [e for e in ENTITIES.values() if e is not current]
    found = order_replacements(current, candidates, set(), (), (Area.KNEE,), [], 20)
    assert found
    assert not any(zone(Area.KNEE, e.movement_type, e.slug, e.equipment) for e in found)


def test_a_sore_back_offers_exercises_with_support_first() -> None:
    current = ENTITIES["barbell-row"]
    candidates = [e for e in ENTITIES.values() if e is not current]
    found = order_replacements(current, candidates, set(), (Area.BACK,), (), [], 3)
    assert found
    assert not any(zone(Area.BACK, e.movement_type, e.slug, e.equipment) for e in found)
    assert all(e.equipment in ("machine", "cable") for e in found)


def test_an_unnamed_pain_still_offers_gentle_replacements() -> None:
    current = ENTITIES["barbell-row"]
    candidates = [e for e in ENTITIES.values() if e is not current]
    found = order_replacements(current, candidates, set(), (Area.OTHER,), (), [], 3)
    assert found
    assert all(e.equipment in ("machine", "cable") for e in found)
