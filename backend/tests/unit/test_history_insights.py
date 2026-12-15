from datetime import date, timedelta
from decimal import Decimal

from app.domain.entities.exercise import Muscle
from app.domain.entities.workout import SetType
from app.domain.services.history_insights import history_insights
from tests.unit.test_muscle_trend import WORK, exercise, workout

LAST = date(2026, 12, 16)


def test_nothing_to_say_without_workouts() -> None:
    assert history_insights([], {}) is None


def test_how_often_and_which_muscles_in_the_recent_weeks() -> None:
    bench = exercise(1, Muscle.CHEST, (Muscle.TRICEPS,))
    squat = exercise(2, Muscle.QUADRICEPS)
    done = [
        # Three workouts a week for four weeks.
        workout(LAST - timedelta(days=d), 1, [("60", 8, WORK)] * 3 + [("20", 8, SetType.WARMUP)])
        for d in (0, 2, 4, 7, 9, 11, 14, 16, 18, 21, 23, 25)
    ] + [workout(LAST - timedelta(days=1), 2, [("80", 5, WORK)])]
    found = history_insights(done, {1: bench, 2: squat})
    assert found is not None
    assert found.last_day == LAST and found.workouts == 13
    assert Decimal(3) <= found.per_week <= Decimal("3.5")
    assert found.most[0].muscle == Muscle.CHEST
    # The warm-up is not counted: 12 workouts x 3 sets of chest and a half for the triceps.
    assert found.most[0].share > found.most[1].share
    assert Muscle.CALVES in [row.muscle for row in found.forgotten]
    assert Muscle.CHEST not in [row.muscle for row in found.forgotten]


def test_an_old_habit_does_not_count_when_the_recent_one_differs() -> None:
    bench = exercise(1, Muscle.CHEST)
    old = [workout(LAST - timedelta(days=300 + d), 1, [("50", 8, WORK)]) for d in range(0, 60, 2)]
    recent = [workout(LAST - timedelta(days=d), 1, [("60", 8, WORK)]) for d in (0, 7)]
    found = history_insights(old + recent, {1: bench})
    assert found is not None and found.per_week == Decimal(1)
