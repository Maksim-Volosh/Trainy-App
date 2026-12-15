"""Which movements load which part of the body, and what follows from it.

Nothing is forbidden: the table only orders replacements, shows a note and says
which exercises a sore area is about.
"""

from collections.abc import Iterable, Mapping

from app.domain.entities.exercise import ExerciseEntity, MovementType, Muscle
from app.domain.entities.limit import LimitEntity
from app.domain.entities.preferences import Area
from app.engine.types import BreakReason

_DIPS = {"dips-chest", "dips-triceps", "assisted-dips", "bench-dips"}
_ROWS = {"barbell-row", "pendlay-row", "tbar-row"}


def in_zone(area: Area, slug: str | None, movement: str, equipment: str) -> bool:
    """Whether the movement is one the area asks to be careful with."""
    match area:
        case Area.SHOULDER:
            return movement in ("vertical_press", "raise") or slug in _DIPS
        case Area.ELBOW:
            return movement in ("elbow_flexion", "elbow_extension")
        case Area.WRIST:
            return (
                movement in ("horizontal_press", "vertical_press")
                or (movement in ("elbow_flexion", "elbow_extension") and equipment == "barbell")
                or slug in _DIPS | {"push-ups", "front-squat"}
            )
        case Area.KNEE:
            return movement == "squat" or slug == "leg-extension"
        case Area.BACK:
            return (
                movement == "hip_hinge"
                or slug in _ROWS
                or (movement == "squat" and equipment == "barbell")
            )
        case Area.OTHER:
            return True


def covers(area: Area, exercise: ExerciseEntity) -> bool:
    return in_zone(area, exercise.slug, exercise.movement_type, exercise.equipment)


def loads_any(areas: Iterable[Area], exercise: ExerciseEntity) -> bool:
    return any(covers(area, exercise) for area in areas)


_LOWER_BODY = {Muscle.QUADRICEPS, Muscle.HAMSTRINGS, Muscle.GLUTES, Muscle.CALVES}
_LEGS_LEFT = (Muscle.HAMSTRINGS, Muscle.GLUTES, Muscle.CALVES)


def spare_excluded(
    slugs: list[str], excluded: Iterable[Area], library: Mapping[str, ExerciseEntity]
) -> tuple[list[str], list[tuple[Area, str, str | None]]]:
    """Exercises of the day that load an excluded area, swapped for the ones that do not.

    The swap shares the main muscle; when no such exercise is left (no quadriceps work with
    a bad knee), a muscle of the same half of the body takes its place. Where there is
    nothing, the exercise just leaves the day. The swaps come with it: the area, what was
    taken out and what took its place.
    """
    areas = [area for area in excluded if area != Area.OTHER]
    if not areas:
        return slugs, []
    taken = set(slugs)
    swaps: list[tuple[Area, str, str | None]] = []
    curated = [e for slug, e in library.items() if not slug.startswith("g-")]
    result = []
    for slug in slugs:
        current = library.get(slug)
        if current is None or not loads_any(areas, current):
            result.append(slug)
            continue
        area = next(a for a in areas if covers(a, current))
        free = [e for e in curated if e.slug not in taken and not loads_any(areas, e)]
        main = current.primary_muscles[:1]
        same = [e for e in free if e.primary_muscles[:1] == main]
        lower = [e for e in free if e.primary_muscles[:1] and e.primary_muscles[0] in _LEGS_LEFT]
        pool = same or (lower if main and main[0] in _LOWER_BODY else [])

        def closeness(e: ExerciseEntity, current: ExerciseEntity = current) -> tuple[object, ...]:
            return (
                e.movement_type != current.movement_type,
                e.is_compound != current.is_compound,
                e.equipment not in ("machine", "cable", "dumbbell"),
                e.slug or "",
            )

        best = min(pool, key=closeness) if pool else None
        swaps.append((area, slug, best.slug if best else None))
        if best:
            taken.add(best.slug or "")
            result.append(best.slug or "")
    return result, swaps


def pain_of(limits: Iterable[LimitEntity], exercise: ExerciseEntity) -> LimitEntity | None:
    """The oldest active limit that holds the exercise."""
    return next(
        (
            limit
            for limit in limits
            if limit.exercise_id == exercise.id
            or (limit.exercise_id is None and covers(limit.area, exercise))
        ),
        None,
    )


def break_reason_for(
    reason: BreakReason, limits: Iterable[LimitEntity], exercise: ExerciseEntity
) -> BreakReason:
    """An injury with a named area concerns only the exercises of that area.

    For the others the pause was plain rest: a sore shoulder says nothing about squats.
    """
    areas = [limit.area for limit in limits if limit.exercise_id is None]
    if reason != BreakReason.INJURY or not areas:
        return reason
    return reason if any(covers(area, exercise) for area in areas) else BreakReason.REST


def caution_note(area: Area, slug: str | None, movement: str, equipment: str) -> str | None:
    """The key of the note about a watched area under an exercise."""
    if area == Area.SHOULDER:
        # The shoulder is also about the bench press, which the zone does not hold.
        if slug == "upright-row":
            return "upright_row"
        if movement == MovementType.RAISE:
            return "raise"
        if movement == MovementType.VERTICAL_PRESS or slug in _DIPS:
            return "overhead"
        if movement == MovementType.HORIZONTAL_PRESS:
            return "bench" if equipment in ("barbell", "smith") else "overhead"
        return None
    if not in_zone(area, slug, movement, equipment) or area == Area.OTHER:
        return None
    match area:
        case Area.ELBOW:
            return "elbow_curl" if movement == MovementType.ELBOW_FLEXION else "elbow_extension"
        case Area.WRIST:
            elbow = movement in (MovementType.ELBOW_FLEXION, MovementType.ELBOW_EXTENSION)
            return "wrist_curl" if elbow else "wrist_press"
        case Area.KNEE:
            return "knee_squat" if movement == MovementType.SQUAT else "knee_extension"
        case Area.BACK:
            if movement == MovementType.HIP_HINGE:
                return "back_hinge"
            return "back_squat" if movement == MovementType.SQUAT else "back_row"
    return None


def note_for(
    exercise: ExerciseEntity, cautions: Iterable[Area], limits: Iterable[LimitEntity]
) -> str | None:
    """The note of the first watched area (in the order of `Area`) the exercise belongs to."""
    watched = set(cautions) | {limit.area for limit in limits}
    for area in Area:
        if area in watched and (
            note := caution_note(area, exercise.slug, exercise.movement_type, exercise.equipment)
        ):
            return note
    return None


def order_replacements(
    current: ExerciseEntity,
    candidates: list[ExerciseEntity],
    done: set[int],
    cautions: Iterable[Area],
    excluded: Iterable[Area],
    limits: list[LimitEntity],
    count: int,
) -> list[ExerciseEntity]:
    """Alike exercises, those that load a watched area less coming first.

    `candidates` are the exercises sharing a muscle with the current one, as a primary
    or a secondary. One the user marked as unpleasant is not offered at all.
    """
    marked = {limit.exercise_id for limit in limits}
    own = [limit.area for limit in limits if limit.exercise_id == current.id]
    areas = set(cautions) | {limit.area for limit in limits if limit.exercise_id is None}
    areas |= set(own)
    areas |= {area for area in excluded if area != Area.OTHER}
    muscles = set(current.primary_muscles)
    out = [area for area in excluded if area != Area.OTHER]
    pool = [e for e in candidates if e.id not in marked and not loads_any(out, e)]

    def usual(e: ExerciseEntity) -> tuple[bool, bool, str]:
        return e.id not in done, e.equipment != current.equipment, e.name

    # "Other" names no zone: nothing is told apart by it, so it only asks for a gentle pick.
    gentle = bool({Area.BACK, Area.OTHER} & areas)
    zones = areas - {Area.OTHER}

    def loads(e: ExerciseEntity) -> bool:
        return any(covers(area, e) for area in zones)

    alike = sorted(
        (
            e
            for e in pool
            if e.movement_type == current.movement_type and muscles & set(e.primary_muscles)
        ),
        key=lambda e: (loads(e), *usual(e)),
    )
    sore = bool(own) or any(covers(area, current) for area in areas)
    if not sore:
        return alike[:count]

    def spared(e: ExerciseEntity) -> tuple[bool, bool, bool, bool, bool, str]:
        # For a press overhead the closest thing is a press on an incline.
        incline = current.movement_type == MovementType.VERTICAL_PRESS and (
            e.slug or ""
        ).startswith("incline")
        # A sore back or an unnamed pain: something with support (a machine, a cable) first.
        unsupported = gentle and e.equipment not in ("machine", "cable")
        return not incline, unsupported, not e.is_compound, *usual(e)

    first = sorted((e for e in pool if not loads(e)), key=spared)[:3]
    machines = sorted(
        (
            e
            for e in pool
            if e not in first
            and e.equipment in ("machine", "cable")
            and muscles & set(e.primary_muscles)
        ),
        key=lambda e: (e.movement_type != current.movement_type, *usual(e)),
    )[:1]
    rest = [e for e in alike if e not in first and e not in machines]
    return [*first, *machines, *rest][:count]
