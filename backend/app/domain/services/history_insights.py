"""What a user's workout history says: how often they train and which muscles get the work."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.domain.entities.exercise import ExerciseEntity, Muscle
from app.domain.entities.workout import WorkoutEntity
from app.domain.services.muscle_volume import set_count, shares

# The recent habit, not the whole past: a year ago may have looked different.
WINDOW_DAYS = 84
_SHOWN = 3
# A muscle with less than this share of the sets is "forgotten".
_FORGOTTEN_SHARE = Decimal("0.03")


@dataclass(frozen=True)
class MuscleShare:
    muscle: Muscle
    share: Decimal  # of all counted sets, 0 to 1


@dataclass(frozen=True)
class HistoryInsights:
    first_day: date
    last_day: date
    workouts: int
    per_week: Decimal  # workouts a week in the recent window, to a half
    most: list[MuscleShare]
    forgotten: list[MuscleShare]


def history_insights(
    workouts: list[WorkoutEntity], exercises: dict[int, ExerciseEntity]
) -> HistoryInsights | None:
    days = sorted({w.performed_on for w in workouts})
    if not days:
        return None
    last = days[-1]
    recent = [d for d in days if d > last - timedelta(days=WINDOW_DAYS)]
    # Whole weeks from the first recent workout to the last one, at least one.
    weeks = max(1, -(-((last - recent[0]).days + 1) // 7))
    per_week = (Decimal(len(recent)) / weeks * 2).quantize(Decimal(1)) / 2

    totals = dict.fromkeys(Muscle, Decimal(0))
    for workout in workouts:
        if workout.performed_on <= last - timedelta(days=WINDOW_DAYS):
            continue
        for item in workout.exercises:
            exercise = exercises.get(item.exercise_id)
            sets = set_count(workout, item)
            if exercise is None or not sets:
                continue
            for muscle, share in shares(exercise).items():
                totals[muscle] += share * sets
    everything = sum(totals.values(), Decimal(0))
    ranked = sorted(
        (MuscleShare(m, v / everything if everything else Decimal(0)) for m, v in totals.items()),
        key=lambda row: row.share,
        reverse=True,
    )
    return HistoryInsights(
        first_day=days[0],
        last_day=last,
        workouts=len(days),
        per_week=per_week,
        most=[row for row in ranked[:_SHOWN] if row.share > 0],
        forgotten=[row for row in reversed(ranked) if row.share < _FORGOTTEN_SHARE][:_SHOWN],
    )
