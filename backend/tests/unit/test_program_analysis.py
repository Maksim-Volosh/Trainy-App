from datetime import date
from decimal import Decimal

from app.domain.entities.exercise import Muscle, MuscleGroup
from app.domain.entities.preferences import Experience
from app.domain.entities.program import (
    DayEntity,
    DayExerciseEntity,
    NamedDayExerciseEntity,
    ProgramEntity,
    Schedule,
)
from app.domain.services.program_analysis import Analysis, Kind, Verdict, analyze
from app.domain.services.program_norms import ProgramNorms
from app.engine.types import Progression, Scheme, Target
from tests.unit.library import ENTITIES

BY_ID = {e.id: e for e in ENTITIES.values()}
NORMS = ProgramNorms()


def _row(slug: str, sets: int) -> NamedDayExerciseEntity:
    plan = DayExerciseEntity(
        ENTITIES[slug].id, Scheme.STRAIGHT, sets, 8, 12, None, Progression.REPS, False
    )
    return NamedDayExerciseEntity(slug, plan, slug)


def _program(*days: list[tuple[str, int]]) -> ProgramEntity:
    return ProgramEntity(
        1,
        1,
        "p",
        Schedule.ROTATION,
        True,
        date(2026, 1, 1),
        Target(Scheme.STRAIGHT, 3, 8, 12),
        tuple(
            DayEntity(i, f"day {i}", (), tuple(_row(s, n) for s, n in rows))
            for i, rows in enumerate(days, start=1)
        ),
        (),
    )


def _run(
    program: ProgramEntity,
    experience: Experience | None = Experience.ONE_TO_THREE,
    accents: tuple[MuscleGroup, ...] = (),
    **extra: object,
) -> Analysis:
    return analyze(program, BY_ID, experience, accents, NORMS, **extra)  # type: ignore[arg-type]


def _kinds(result: Analysis, kind: Kind) -> list[Muscle | None]:
    return [f.muscle for f in result.findings if f.kind == kind]


# Two days, each worked twice a week with every muscle at 6+ sets.
FULL_BODY = [
    ("bench-press", 3),
    ("db-shoulder-press", 2),
    ("db-lateral-raise", 3),
    ("lat-pulldown", 3),
    ("barbell-row", 2),
    ("rear-db-raise", 2),
    ("db-curl", 2),
    ("rope-pushdown", 2),
    ("squat", 3),
    ("romanian-deadlift", 2),
    ("hip-thrust", 2),
    ("standing-calf-raise", 3),
    ("cable-crunch", 3),
]


def test_a_full_program_trained_twice_a_week_has_nothing_to_add() -> None:
    result = _run(_program(FULL_BODY, FULL_BODY), days_per_week=2)
    assert result.findings == ()
    assert result.verdict == Verdict.GOOD


def test_an_empty_program_misses_every_muscle() -> None:
    result = _run(_program())
    assert result.verdict == Verdict.NEEDS_WORK
    assert Muscle.CHEST in _kinds(result, Kind.MISSING)
    assert Muscle.ADDUCTORS not in _kinds(result, Kind.MISSING)


def test_a_muscle_without_a_single_set_is_missing() -> None:
    day = [r for r in FULL_BODY if r[0] != "cable-crunch"]
    result = _run(_program(day, day))
    assert _kinds(result, Kind.MISSING) == [Muscle.ABS]
    assert result.verdict == Verdict.NEEDS_WORK


def test_a_beginner_needs_four_sets_and_the_rest_six() -> None:
    thin = [("bench-press", 2)] + [r for r in FULL_BODY if r[0] != "bench-press"]
    program = _program(thin, thin)
    assert _kinds(_run(program, Experience.BEGINNER), Kind.LOW) == []
    assert Muscle.CHEST in _kinds(_run(program, Experience.OVER_THREE), Kind.LOW)
    chest = [("bench-press", 1)] + [r for r in FULL_BODY if r[0] != "bench-press"]
    assert Muscle.CHEST in _kinds(_run(_program(chest, chest), Experience.BEGINNER), Kind.LOW)


def test_more_than_nine_sets_is_much_unless_the_group_is_an_accent() -> None:
    heavy = [("bench-press", 6)] + [r for r in FULL_BODY if r[0] != "bench-press"]
    program = _program(heavy, heavy)  # chest: 12 a week
    assert Muscle.CHEST in _kinds(_run(program), Kind.HIGH)
    assert Muscle.CHEST not in _kinds(_run(program, accents=(MuscleGroup.CHEST,)), Kind.HIGH)
    over = [("bench-press", 8)] + [r for r in FULL_BODY if r[0] != "bench-press"]
    assert Muscle.CHEST in _kinds(
        _run(_program(over, over), accents=(MuscleGroup.CHEST,)), Kind.HIGH
    )


def test_a_muscle_worked_once_a_week_is_told_to_come_back() -> None:
    one = [r for r in FULL_BODY if r[0] != "cable-crunch"] + [("cable-crunch", 6)]
    other = [r for r in FULL_BODY if r[0] != "cable-crunch"]
    result = _run(_program(one, other), days_per_week=2)
    assert _kinds(result, Kind.FREQUENCY) == [Muscle.ABS]


def test_pushing_without_pulling_is_unbalanced() -> None:
    day = [
        ("bench-press", 5),
        ("ohp", 5),
        ("lat-pulldown", 1),
        ("squat", 4),
        ("romanian-deadlift", 4),
    ]
    result = _run(_program(day, day))
    balance = next(f for f in result.findings if f.kind == Kind.PUSH_PULL)
    assert balance.lacking == "pull"


def test_no_legs_is_unbalanced_between_upper_and_lower() -> None:
    upper = [r for r in FULL_BODY if r[0] not in {"squat", "romanian-deadlift", "hip-thrust"}]
    result = _run(_program(upper, upper))
    assert any(f.kind == Kind.UPPER_LOWER for f in result.findings)


def test_a_day_longer_than_the_time_given_is_mentioned() -> None:
    result = _run(
        _program(FULL_BODY, FULL_BODY),
        day_minutes={"day 1": 95, "day 2": 62},
        budget_minutes=60,
    )
    times = [f for f in result.findings if f.kind == Kind.TIME]
    assert [f.day for f in times] == ["day 1"]
    assert times[0].value == Decimal(95)


def test_helping_muscles_count_as_half_a_set() -> None:
    result = _run(_program([("bench-press", 4)]))
    assert result.sets[Muscle.CHEST] == Decimal(4)
    assert result.sets[Muscle.TRICEPS] == Decimal(2)


def test_too_much_alone_never_makes_the_verdict_severe() -> None:
    heavy = [
        ("bench-press", 8),
        ("db-curl", 8),
        *[r for r in FULL_BODY if r[0] not in {"bench-press", "db-curl"}],
    ]
    result = _run(_program(heavy, heavy), days_per_week=2)
    assert Kind.HIGH in {f.kind for f in result.findings}
    assert result.verdict == Verdict.CAN_IMPROVE
