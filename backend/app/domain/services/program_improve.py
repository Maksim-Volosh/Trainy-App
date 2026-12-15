"""Where a program lacks sets and which exercises could fill the gap.

For every muscle with too few sets (and every lagging muscle of a group picked as a priority)
it names the day to add to and up to three exercises, the first one recommended. Nothing
is changed here: the person chooses, and the choice is applied to a copy of the program.
"""

import math
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from decimal import Decimal

from app.domain.entities.exercise import (
    Equipment,
    ExerciseEntity,
    Muscle,
    MuscleGroup,
    RecordType,
)
from app.domain.entities.limit import LimitEntity
from app.domain.entities.preferences import Area, Experience
from app.domain.entities.program import ProgramEntity
from app.domain.services.areas import loads_any
from app.domain.services.program_analysis import NOT_REPORTED, Analysis, Kind, week_visits
from app.domain.services.program_norms import GROUP_MUSCLES, ProgramNorms, group_of

OPTIONS = 3
MIN_SETS = 2
MAX_SETS = 4
_EASY_FOR_BEGINNER = {Equipment.MACHINE, Equipment.CABLE, Equipment.DUMBBELL}


@dataclass(frozen=True)
class Gap:
    muscle: Muscle
    kind: Kind  # missing, low, or high when it is only a priority being raised
    sets: Decimal  # now, a week
    target: int  # sets a week it is brought to
    day_id: int  # the day the exercise is added to, unless the person picks another
    sets_per_visit: int
    options: tuple[ExerciseEntity, ...]  # the first one is recommended


def _needs(
    analysis: Analysis,
    accents: Collection[MuscleGroup],
    experience: Experience | None,
    norms: ProgramNorms,
) -> list[tuple[Muscle, Kind, int]]:
    """Muscles to bring up and to how many sets a week."""
    minimum = norms.minimum(experience)
    found: dict[Muscle, tuple[Kind, int]] = {}
    for finding in analysis.findings:
        if finding.kind in (Kind.MISSING, Kind.LOW) and finding.muscle is not None:
            found[finding.muscle] = (finding.kind, minimum)
    # A priority raises only the muscles of its group that lag behind.
    for group in accents:
        for muscle in GROUP_MUSCLES[group]:
            if muscle in NOT_REPORTED or muscle in found:
                continue
            if analysis.sets[muscle] < norms.max_sets:
                found[muscle] = (Kind.HIGH, norms.max_accent)
    return [(m, kind, target) for m, (kind, target) in found.items()]


def _day_for(
    program: ProgramEntity,
    exercises: Mapping[int, ExerciseEntity],
    muscle: Muscle,
    analysis: Analysis,
    norms: ProgramNorms,
    taken: Mapping[int, int],
) -> int:
    """The day that fits best: another day than the one that already trains the muscle when it is
    trained too seldom, else a day with the neighbours of its group; the shorter day wins."""
    group = group_of(muscle)
    seldom = analysis.times[muscle] < norms.min_frequency

    def score(day_id: int) -> tuple[bool, int, int]:
        day = next(d for d in program.days if d.id == day_id)
        worked: set[Muscle] = set()
        sets = taken.get(day_id, 0)
        for row in day.exercises:
            exercise = exercises.get(row.plan.exercise_id)
            if exercise is not None:
                worked |= set(exercise.primary_muscles)
                sets += row.plan.sets
        here = muscle in worked
        neighbours = sum(1 for m in worked if group_of(m) == group)
        return (here if seldom else not neighbours, -neighbours if not seldom else 0, sets)

    return min((d.id for d in program.days), key=score)


def _candidates(
    muscle: Muscle,
    library: Iterable[ExerciseEntity],
    used: set[int],
    experience: Experience | None,
    cautions: Collection[Area],
    excluded: Collection[Area],
    limits: list[LimitEntity],
) -> tuple[ExerciseEntity, ...]:
    marked = {limit.exercise_id for limit in limits}
    pool = [
        e
        for e in library
        if e.owner_id is None
        and not (e.slug or "").startswith("g-")
        and e.record_type == RecordType.WEIGHTED
        and muscle in e.primary_muscles
        and e.id not in used
        and e.id not in marked
        and not loads_any(excluded, e)
    ]
    beginner = experience == Experience.BEGINNER

    def rank(e: ExerciseEntity) -> tuple[bool, bool, str]:
        gentle = e.equipment in _EASY_FOR_BEGINNER if beginner else e.is_compound
        return loads_any(cautions, e), not gentle, e.name

    ordered = sorted(pool, key=rank)
    # Different kinds of equipment first: a choice is not three copies of one exercise.
    chosen: list[ExerciseEntity] = []
    for e in ordered:
        if len(chosen) < OPTIONS and all(e.equipment != c.equipment for c in chosen):
            chosen.append(e)
    chosen += [e for e in ordered if e not in chosen][: OPTIONS - len(chosen)]
    return tuple(chosen)


def suggest_gaps(
    program: ProgramEntity,
    exercises: Mapping[int, ExerciseEntity],
    analysis: Analysis,
    accents: Collection[MuscleGroup],
    experience: Experience | None,
    norms: ProgramNorms,
    cautions: Collection[Area],
    excluded: Collection[Area],
    limits: list[LimitEntity],
    days_per_week: int | None = None,
) -> list[Gap]:
    if not program.days:
        return []
    visits = week_visits(program, days_per_week)
    used = {row.plan.exercise_id for day in program.days for row in day.exercises}
    library = list(exercises.values())
    gaps: list[Gap] = []
    taken: dict[int, int] = {}
    for muscle, kind, target in _needs(analysis, accents, experience, norms):
        options = _candidates(muscle, library, used, experience, cautions, excluded, limits)
        if not options:
            continue
        day_id = _day_for(program, exercises, muscle, analysis, norms, taken)
        needed = max(1, math.ceil(target - analysis.sets[muscle]))
        times = max(Decimal(1), visits[day_id])
        per_visit = min(MAX_SETS, max(MIN_SETS, math.ceil(Decimal(needed) / times)))
        taken[day_id] = taken.get(day_id, 0) + per_visit
        used.add(options[0].id)
        gaps.append(Gap(muscle, kind, analysis.sets[muscle], target, day_id, per_visit, options))
    return gaps
