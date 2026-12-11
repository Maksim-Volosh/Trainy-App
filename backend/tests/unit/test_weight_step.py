"""The weight step the history is allowed to refine: only on machines and cables."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.application.use_cases.suggest_exercise import SuggestExercise
from app.domain.entities.exercise import Equipment, ExerciseEntity, MovementType, Muscle
from app.domain.entities.workout import HistoryEntry, SetEntity, SetType
from app.engine.config import EngineConfig
from app.engine.types import WeightType

START = date(2026, 3, 2)


def exercise(equipment: Equipment, step: str) -> ExerciseEntity:
    return ExerciseEntity(
        id=1,
        owner_id=None,
        slug=None,
        name="x",
        name_en=None,
        synonyms=(),
        primary_muscles=(Muscle.BICEPS,),
        secondary_muscles=(),
        equipment=equipment,
        movement_type=MovementType.HORIZONTAL_PRESS,
        is_compound=False,
        weight_type=WeightType.TOTAL,  # type: ignore[arg-type]
        step=Decimal(step),
        images=(),
        technique=(),
    )


def history(*weights: str) -> list[HistoryEntry]:
    """One set of ten per workout."""
    return [
        HistoryEntry(
            n,
            START + timedelta(n),
            (SetEntity(SetType.WORK, Decimal(w), 10, None, None),),
            False,
        )
        for n, w in enumerate(weights)
    ]


def step_of(
    equipment: Equipment,
    default: str,
    *weights: str,
    own: str | None = None,
    weight_type: WeightType = WeightType.TOTAL,
) -> Decimal:
    return SuggestExercise(EngineConfig()).step_for(
        exercise(equipment, default),
        None if own is None else Decimal(own),
        weight_type,
        history(*weights),
    )


@pytest.mark.parametrize("equipment", [Equipment.MACHINE, Equipment.CABLE])
def test_the_step_of_a_stack_follows_the_weights_used(equipment: Equipment) -> None:
    assert step_of(equipment, "5", "60", "62.5") == Decimal("2.5")
    assert step_of(equipment, "5", "20", "21.25") == Decimal("1.25")


@pytest.mark.parametrize(
    "equipment",
    [
        Equipment.BARBELL,
        Equipment.DUMBBELL,
        Equipment.SMITH,
        Equipment.BODYWEIGHT,
        Equipment.OTHER,
    ],
)
def test_other_equipment_keeps_its_step(equipment: Equipment) -> None:
    assert step_of(equipment, "2.5", "8", "11.25") == Decimal("2.5")


@pytest.mark.parametrize("weight_type", [WeightType.ADDED, WeightType.ASSISTED])
def test_added_and_assisted_weight_keeps_its_step(weight_type: WeightType) -> None:
    assert step_of(Equipment.MACHINE, "5", "-12.5", weight_type=weight_type) == Decimal(5)


def test_the_step_is_never_below_the_smallest_plate() -> None:
    assert step_of(Equipment.MACHINE, "5", "8", "9") == Decimal(5)
    assert step_of(Equipment.CABLE, "5", "10.5") == Decimal(5)


def test_a_step_of_the_user_is_kept() -> None:
    assert step_of(Equipment.MACHINE, "5", "62.5", own="5") == Decimal(5)
