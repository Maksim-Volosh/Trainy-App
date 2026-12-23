from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


class Muscle(StrEnum):
    CHEST = "chest"
    LATS = "lats"
    UPPER_BACK = "upper_back"
    FRONT_DELT = "front_delt"
    SIDE_DELT = "side_delt"
    REAR_DELT = "rear_delt"
    BICEPS = "biceps"
    TRICEPS = "triceps"
    QUADRICEPS = "quadriceps"
    HAMSTRINGS = "hamstrings"
    GLUTES = "glutes"
    ADDUCTORS = "adductors"
    CALVES = "calves"
    ABS = "abs"


class MuscleGroup(StrEnum):
    """The big groups a person picks what to improve from."""

    CHEST = "chest"
    BACK = "back"
    SHOULDERS = "shoulders"
    ARMS = "arms"
    LEGS = "legs"
    GLUTES = "glutes"
    ABS = "abs"


class Equipment(StrEnum):
    BARBELL = "barbell"
    DUMBBELL = "dumbbell"
    MACHINE = "machine"
    CABLE = "cable"
    SMITH = "smith"
    BODYWEIGHT = "bodyweight"
    OTHER = "other"


class MovementType(StrEnum):
    HORIZONTAL_PRESS = "horizontal_press"
    VERTICAL_PRESS = "vertical_press"
    HORIZONTAL_PULL = "horizontal_pull"
    VERTICAL_PULL = "vertical_pull"
    SQUAT = "squat"
    HIP_HINGE = "hip_hinge"
    ELBOW_FLEXION = "elbow_flexion"
    ELBOW_EXTENSION = "elbow_extension"
    RAISE = "raise"
    FLY = "fly"
    LEG_ISOLATION = "leg_isolation"
    ABS = "abs"
    OTHER = "other"


class WeightType(StrEnum):
    TOTAL = "total"
    PER_DUMBBELL = "per_dumbbell"
    ADDED = "added"
    ASSISTED = "assisted"


class RecordType(StrEnum):
    """How a set of the exercise is written down.

    For TIME and CARDIO the `reps` of a set hold seconds, and so they do for a set of a FLEX
    exercise marked `timed`. The engine gives no advice on any of them but WEIGHTED.
    """

    WEIGHTED = "weighted"  # weight and repetitions
    TIME = "time"  # a plank, a hang: seconds
    REPS = "reps"  # repetitions only: no weight at all
    FLEX = "flex"  # a set is by repetitions or by seconds, as the person chooses
    CARDIO = "cardio"  # a run, a bike: seconds and, when known, the distance


@dataclass(frozen=True)
class NewExerciseEntity:
    """An exercise a user creates; library exercises are seeded by migrations."""

    owner_id: int
    name: str
    primary_muscles: tuple[Muscle, ...]
    secondary_muscles: tuple[Muscle, ...]
    equipment: Equipment
    movement_type: MovementType
    is_compound: bool
    weight_type: WeightType
    step: Decimal
    record_type: RecordType = RecordType.WEIGHTED
    has_distance: bool = False  # a cardio exercise written with kilometres


@dataclass(frozen=True)
class ExerciseEntity:
    id: int
    owner_id: int | None  # None for library exercises
    name: str
    name_en: str | None  # only library exercises have it
    slug: str | None  # only library exercises have it
    synonyms: tuple[str, ...]
    primary_muscles: tuple[Muscle, ...]  # empty when none of the groups fits
    secondary_muscles: tuple[Muscle, ...]
    equipment: Equipment
    movement_type: MovementType
    is_compound: bool
    weight_type: WeightType
    step: Decimal
    images: tuple[str, ...]
    technique: tuple[str, ...]
    technique_mistakes: tuple[str, ...] = ()
    technique_tips: tuple[str, ...] = ()
    record_type: RecordType = RecordType.WEIGHTED
    has_distance: bool = False


@dataclass(frozen=True)
class ExerciseSettingsEntity:
    """Per-user overrides; None means the exercise default applies."""

    step: Decimal | None
    rest_seconds: int | None
    weight_type: WeightType | None
    note: str | None
    last_set_rest: bool | None  # more rest before the last set: None follows the profile
    # Asked about another style (5 x 5), the user kept the planned range: the weight is
    # worked out for it. Written only by its own answer, never by the settings form.
    range_kept: bool
    # Even targets for this exercise: None follows the user, False is "as before".
    even_targets: bool | None = None


_WITHOUT_WEIGHT = {RecordType.REPS, RecordType.FLEX, RecordType.TIME}


def alike_record(current: ExerciseEntity, other: ExerciseEntity) -> bool:
    """Whether one can stand in for the other: a run for a squat never can.

    An exercise with weight is replaced by one with weight, cardio by cardio, and those done
    by repetitions or by time by each other.
    """
    first, second = current.record_type, other.record_type
    return first == second or {first, second} <= _WITHOUT_WEIGHT
