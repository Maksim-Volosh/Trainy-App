"""How many sets of a muscle a week are enough, and the big groups an accent is chosen from."""

from dataclasses import dataclass
from enum import StrEnum

from app.domain.entities.exercise import Muscle
from app.domain.entities.preferences import Experience


class MuscleGroup(StrEnum):
    CHEST = "chest"
    BACK = "back"
    SHOULDERS = "shoulders"
    ARMS = "arms"
    LEGS = "legs"
    GLUTES = "glutes"
    ABS = "abs"


# Every muscle is in exactly one group; the order is the one shown to the user.
GROUP_MUSCLES: dict[MuscleGroup, tuple[Muscle, ...]] = {
    MuscleGroup.CHEST: (Muscle.CHEST,),
    MuscleGroup.BACK: (Muscle.LATS, Muscle.UPPER_BACK),
    MuscleGroup.SHOULDERS: (Muscle.FRONT_DELT, Muscle.SIDE_DELT, Muscle.REAR_DELT),
    MuscleGroup.ARMS: (Muscle.BICEPS, Muscle.TRICEPS),
    MuscleGroup.LEGS: (Muscle.QUADRICEPS, Muscle.HAMSTRINGS, Muscle.ADDUCTORS, Muscle.CALVES),
    MuscleGroup.GLUTES: (Muscle.GLUTES,),
    MuscleGroup.ABS: (Muscle.ABS,),
}


def group_of(muscle: Muscle) -> MuscleGroup:
    return next(group for group, muscles in GROUP_MUSCLES.items() if muscle in muscles)


@dataclass(frozen=True)
class ProgramNorms:
    """Sets of one muscle in a week. Evidence says gains keep growing up to about 20 sets
    but with little return, and a muscle already grows from 4: so these are soft borders
    to advise by, never a ban."""

    min_beginner: int = 4
    min_trained: int = 6
    max_sets: int = 9
    max_accent: int = 12
    # A muscle trained fewer times a week than this is told to be split over more days.
    min_frequency: int = 2
    max_accents: int = 2
    # Pulling sets against pushing ones, lower body against upper, hamstrings and glutes
    # against quadriceps: the lesser side is told to grow when it is under this share.
    push_pull_ratio: float = 0.6
    lower_upper_ratio: float = 0.4
    hips_knees_ratio: float = 0.5
    # A day may run this much over the minutes the user said before it is mentioned.
    time_tolerance: float = 0.1

    def minimum(self, experience: Experience | None) -> int:
        return self.min_beginner if experience == Experience.BEGINNER else self.min_trained

    def maximum(self, accent: bool) -> int:
        return self.max_accent if accent else self.max_sets
