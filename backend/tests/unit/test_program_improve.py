from app.domain.entities.exercise import Muscle, MuscleGroup
from app.domain.entities.preferences import Area, Experience
from app.domain.entities.program import ProgramEntity
from app.domain.services.program_analysis import Kind, analyze
from app.domain.services.program_improve import Gap, suggest_gaps
from app.domain.services.program_norms import ProgramNorms
from tests.unit.test_program_analysis import BY_ID, FULL_BODY, _program

NORMS = ProgramNorms()


def _gaps(
    program: ProgramEntity,
    experience: Experience | None = Experience.ONE_TO_THREE,
    accents: tuple[MuscleGroup, ...] = (),
    cautions: tuple[Area, ...] = (),
    excluded: tuple[Area, ...] = (),
) -> list[Gap]:
    analysis = analyze(program, BY_ID, experience, accents, NORMS, days_per_week=2)
    return suggest_gaps(
        program, BY_ID, analysis, accents, experience, NORMS, cautions, excluded, [], 2
    )


def _without(slug: str) -> list[tuple[str, int]]:
    return [r for r in FULL_BODY if r[0] != slug]


def test_a_missing_muscle_gets_three_exercises_of_different_equipment() -> None:
    day = _without("cable-crunch")
    (gap,) = _gaps(_program(day, day))
    assert gap.muscle == Muscle.ABS and gap.kind == Kind.MISSING
    assert 2 <= len(gap.options) <= 3
    assert len({e.equipment for e in gap.options}) == len(gap.options)
    assert all(Muscle.ABS in e.primary_muscles for e in gap.options)
    assert 2 <= gap.sets_per_visit <= 4


def test_a_full_program_has_no_gaps_until_a_priority_is_picked() -> None:
    assert _gaps(_program(FULL_BODY, FULL_BODY)) == []
    gaps = _gaps(_program(FULL_BODY, FULL_BODY), accents=(MuscleGroup.SHOULDERS,))
    assert {g.muscle for g in gaps} <= {Muscle.FRONT_DELT, Muscle.SIDE_DELT, Muscle.REAR_DELT}
    assert all(g.target == 12 for g in gaps)
    # Only the lagging ones: the front delt has 7 sets, the others 8 and 6, all under nine.
    assert gaps


def test_a_priority_leaves_a_muscle_alone_that_is_not_lagging() -> None:
    heavy = [("db-shoulder-press", 4), *_without("db-shoulder-press")]
    gaps = _gaps(_program(heavy, heavy), accents=(MuscleGroup.SHOULDERS,))
    assert Muscle.FRONT_DELT not in {g.muscle for g in gaps}


def test_an_area_left_out_leaves_no_exercise_of_it() -> None:
    day = _without("db-lateral-raise")
    without = _gaps(_program(day, day), excluded=(Area.SHOULDER,))
    for gap in without:
        assert all((e.slug or "") != "db-lateral-raise" for e in gap.options)
        assert all(e.movement_type not in ("raise", "vertical_press") for e in gap.options)


def test_an_exercise_already_in_the_program_is_not_offered() -> None:
    day = _without("cable-crunch")
    program = _program(day, day)
    (gap,) = _gaps(program)
    used = {row.plan.exercise_id for d in program.days for row in d.exercises}
    assert not used & {e.id for e in gap.options}


def test_a_beginner_is_offered_gentle_equipment_first() -> None:
    day = _without("cable-crunch")
    (gap,) = _gaps(_program(day, day), experience=Experience.BEGINNER)
    assert gap.options[0].equipment.value in ("machine", "cable", "dumbbell")


def test_the_new_exercise_goes_to_the_other_day_when_the_muscle_is_seldom_trained() -> None:
    once = [*_without("cable-crunch"), ("cable-crunch", 6)]
    other = _without("cable-crunch")
    program = _program(once, other)
    analysis = analyze(program, BY_ID, Experience.ONE_TO_THREE, (), NORMS, days_per_week=2)
    assert analysis.times[Muscle.ABS] == 1
    # Abs is not low (6 sets) but come as an accent to check the day choice.
    gaps = suggest_gaps(
        program, BY_ID, analysis, (MuscleGroup.ABS,), Experience.ONE_TO_THREE, NORMS, (), (), [], 2
    )
    assert gaps and gaps[0].day_id == program.days[1].id
