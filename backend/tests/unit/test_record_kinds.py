from decimal import Decimal

from app.domain.entities.exercise import (
    Equipment,
    ExerciseEntity,
    MovementType,
    Muscle,
    RecordType,
    WeightType,
    alike_record,
)
from app.domain.services.muscle_volume import shares
from app.engine.config import EngineConfig
from app.engine.day_plan import DayItem, estimate_seconds


def make(kind: RecordType) -> ExerciseEntity:
    return ExerciseEntity(
        id=1,
        owner_id=None,
        name="x",
        name_en=None,
        slug=None,
        synonyms=(),
        primary_muscles=(Muscle.QUADRICEPS,),
        secondary_muscles=(),
        equipment=Equipment.BODYWEIGHT,
        movement_type=MovementType.OTHER,
        is_compound=False,
        weight_type=WeightType.ADDED,
        step=Decimal("2.5"),
        images=(),
        technique=(),
        record_type=kind,
    )


def test_what_can_stand_in_for_what() -> None:
    weighted, cardio = make(RecordType.WEIGHTED), make(RecordType.CARDIO)
    assert alike_record(weighted, make(RecordType.WEIGHTED))
    assert not alike_record(weighted, cardio)  # a run never replaces a squat
    assert not alike_record(cardio, make(RecordType.REPS))
    assert alike_record(make(RecordType.REPS), make(RecordType.TIME))
    assert alike_record(make(RecordType.FLEX), make(RecordType.REPS))


def test_cardio_trains_no_muscle_of_the_counter() -> None:
    assert shares(make(RecordType.CARDIO)) == {}
    assert shares(make(RecordType.REPS)) == {Muscle.QUADRICEPS: Decimal(1)}


def test_a_run_adds_its_own_time_to_the_estimate() -> None:
    config = EngineConfig()
    plain = DayItem(0, 1, 0, 0, False, None, (), ())
    run = DayItem(0, 1, 0, 0, False, None, (), (), None, 1200)
    assert estimate_seconds([run], config) - estimate_seconds([plain], config) == 1200
