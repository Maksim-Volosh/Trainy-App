from datetime import date, timedelta

from app.domain.entities.plan import PlanChangeEntity
from app.domain.entities.program import DayEntity, ProgramEntity, Schedule
from app.domain.entities.workout import WorkoutEntity, WorkoutSource
from app.domain.services.next_day import next_day
from app.domain.services.schedule import missed_workout, planned_workouts
from app.engine.types import Scheme, Target

FRIDAY = date(2026, 3, 6)
SATURDAY = FRIDAY + timedelta(days=1)
MONDAY = FRIDAY + timedelta(days=3)


def program(schedule: Schedule = Schedule.WEEKDAYS) -> ProgramEntity:
    return ProgramEntity(
        id=1,
        user_id=1,
        name="p",
        schedule=schedule,
        is_active=True,
        created_on=date(2026, 3, 1),
        defaults=Target(Scheme.STRAIGHT, 3, 8, 12),
        days=(DayEntity(1, "A", (1,), ()), DayEntity(2, "B", (5,), ())),
        adjustments=(),
    )


def done(day: date, day_id: int) -> WorkoutEntity:
    return WorkoutEntity(
        id=1,
        user_id=1,
        performed_on=day,
        source=WorkoutSource.PROGRAM,
        started_at=None,
        finished_at=None,
        program_day_id=day_id,
        day_name=None,
        feeling=None,
        felt_easier=None,
        note=None,
        break_reason=None,
        rest=None,
        exercises=(),
    )


def move(to: date | None) -> list[PlanChangeEntity]:
    return [PlanChangeEntity(2, FRIDAY, to, None)]


def dates(changes: list[PlanChangeEntity]) -> list[tuple[date, int]]:
    return [(p.on, p.day_id) for p in planned_workouts(program(), changes, FRIDAY, MONDAY)]


def test_a_move_changes_one_date_only() -> None:
    assert dates([]) == [(FRIDAY, 2), (MONDAY, 1)]
    assert dates(move(SATURDAY)) == [(SATURDAY, 2), (MONDAY, 1)]
    assert dates(move(None)) == [(MONDAY, 1)]
    next_week = planned_workouts(program(), move(SATURDAY), MONDAY, MONDAY + timedelta(days=4))
    assert next_week[-1].on == FRIDAY + timedelta(days=7)


def test_a_passed_day_without_a_workout_is_missed() -> None:
    missed = missed_workout(program(), [], [], SATURDAY)

    assert missed is not None and (missed.on, missed.day_id) == (FRIDAY, 2)
    assert missed_workout(program(), [], [done(FRIDAY, 2)], SATURDAY) is None
    assert missed_workout(program(), move(None), [done(date(2026, 3, 2), 1)], SATURDAY) is None
    assert missed_workout(program(), [], [done(SATURDAY, 2)], MONDAY) is None
    assert missed_workout(program(Schedule.ROTATION), [], [], SATURDAY) is None


def test_the_moved_day_comes_next() -> None:
    chosen = next_day(program(), [], SATURDAY, move(SATURDAY))

    assert chosen is not None and chosen.id == 2
    rotation = next_day(program(Schedule.ROTATION), [], SATURDAY, move(SATURDAY))
    assert rotation is not None and rotation.id == 2
