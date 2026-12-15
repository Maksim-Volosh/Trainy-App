"""Which way of splitting the week a workout history looks like."""

from collections import Counter
from datetime import timedelta
from decimal import Decimal
from enum import StrEnum

from app.domain.entities.exercise import ExerciseEntity, Muscle
from app.domain.entities.workout import WorkoutEntity
from app.domain.services.history_insights import WINDOW_DAYS
from app.domain.services.muscle_volume import set_count, shares


class Style(StrEnum):
    FULL_BODY = "full_body"
    UPPER_LOWER = "upper_lower"
    PPL = "ppl"
    BRO_SPLIT = "bro_split"


_LOWER = frozenset(
    (Muscle.QUADRICEPS, Muscle.HAMSTRINGS, Muscle.GLUTES, Muscle.ADDUCTORS, Muscle.CALVES)
)
_PUSH = frozenset((Muscle.CHEST, Muscle.FRONT_DELT, Muscle.SIDE_DELT, Muscle.TRICEPS))
# Parts a classic split gives a day each; the legs are a day in every split, so not told apart.
_BRO_DAYS = {
    "chest": frozenset((Muscle.CHEST,)),
    "back": frozenset((Muscle.LATS, Muscle.UPPER_BACK)),
    "shoulders": frozenset((Muscle.FRONT_DELT, Muscle.SIDE_DELT, Muscle.REAR_DELT)),
    "arms": frozenset((Muscle.BICEPS, Muscle.TRICEPS)),
}
_MIN_WORKOUTS = 6
_BOTH = Decimal("0.2")  # a day with at least this share of each half trains the whole body
_ONE_SIDE = Decimal("0.75")
_ONE_PART = Decimal("0.65")
_PART_RETURNS = 2


def _classify(totals: dict[Muscle, Decimal]) -> tuple[str, str | None] | None:
    """The kind of a day (full, legs, push, pull, upper) and the muscle part that rules it."""
    lower = sum((v for m, v in totals.items() if m in _LOWER), Decimal(0))
    upper = sum((v for m, v in totals.items() if m not in _LOWER and m != Muscle.ABS), Decimal(0))
    if lower + upper == 0:
        return None
    lower_share = lower / (lower + upper)
    if lower_share >= 1 - _BOTH:
        return "legs", None
    if lower_share > _BOTH:
        return "full", None
    push = sum((v for m, v in totals.items() if m in _PUSH), Decimal(0)) / upper
    kind = "push" if push >= _ONE_SIDE else "pull" if push <= 1 - _ONE_SIDE else "upper"
    ruling = next(
        (
            name
            for name, part in _BRO_DAYS.items()
            if sum((totals[m] for m in part), Decimal(0)) / upper >= _ONE_PART
        ),
        None,
    )
    return kind, ruling


def detect_style(
    workouts: list[WorkoutEntity], exercises: dict[int, ExerciseEntity]
) -> Style | None:
    """The split of the recent weeks, or None when the workouts do not follow one."""
    if not workouts:
        return None
    last = max(w.performed_on for w in workouts)
    kinds: Counter[str] = Counter()
    parts: Counter[str] = Counter()
    for workout in workouts:
        if workout.performed_on <= last - timedelta(days=WINDOW_DAYS):
            continue
        totals = dict.fromkeys(Muscle, Decimal(0))
        for item in workout.exercises:
            exercise = exercises.get(item.exercise_id)
            sets = set_count(workout, item)
            if exercise is not None and sets:
                for muscle, share in shares(exercise).items():
                    totals[muscle] += share * sets
        found = _classify(totals)
        if found is not None:
            kinds[found[0]] += 1
            if found[1]:
                parts[found[1]] += 1
    count = sum(kinds.values())
    if count < _MIN_WORKOUTS:
        return None
    pushes_and_pulls = kinds["push"] + kinds["pull"]
    upper_days = pushes_and_pulls + kinds["upper"]
    if kinds["full"] >= count * Decimal("0.6"):
        return Style.FULL_BODY
    # A day for each part, week after week: at least three parts return.
    if sum(1 for n in parts.values() if n >= _PART_RETURNS) >= 3:
        return Style.BRO_SPLIT
    if pushes_and_pulls >= count * Decimal("0.3") and kinds["legs"] >= count * Decimal("0.1"):
        return Style.PPL
    if upper_days + kinds["legs"] >= count * Decimal("0.6") and kinds["upper"] > pushes_and_pulls:
        return Style.UPPER_LOWER
    return None
