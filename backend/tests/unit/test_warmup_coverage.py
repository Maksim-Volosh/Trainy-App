from dataclasses import replace

from app.domain.entities.exercise import Muscle
from app.domain.services.warmup_coverage import warmed_by
from tests.unit.library import ENTITIES

PRESS = replace(
    ENTITIES["bench-press"],
    primary_muscles=(Muscle.CHEST,),
    secondary_muscles=(Muscle.TRICEPS, Muscle.FRONT_DELT),
    is_compound=True,
)


def test_a_basic_exercise_warms_its_muscle_and_the_arm_it_helped_with() -> None:
    assert warmed_by(PRESS) == {Muscle.CHEST, Muscle.TRICEPS}


def test_an_isolation_exercise_warms_only_its_own_muscle() -> None:
    fly = replace(PRESS, is_compound=False)
    assert warmed_by(fly) == {Muscle.CHEST}


def test_a_row_warms_the_biceps_but_not_the_rear_delt() -> None:
    row = replace(
        PRESS,
        primary_muscles=(Muscle.UPPER_BACK,),
        secondary_muscles=(Muscle.LATS, Muscle.BICEPS, Muscle.REAR_DELT),
    )
    assert warmed_by(row) == {Muscle.UPPER_BACK, Muscle.BICEPS}
