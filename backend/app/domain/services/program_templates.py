"""Ready programs and how the answers of the questionnaire shape them.

The order of the exercises in a day is their priority: compound ones go first.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from app.domain.entities.exercise import ExerciseEntity
from app.domain.entities.preferences import Area, Experience, Goal, ProfileEntity
from app.domain.services.areas import spare_excluded
from app.engine.types import Progression


@dataclass(frozen=True)
class TemplateExercise:
    slug: str
    sets: int
    reps_low: int
    reps_high: int
    progression: Progression
    custom: bool  # its target differs from the program's


@dataclass(frozen=True)
class Change:
    """An exercise taken out of a day because of an area, and what took its place."""

    area: Area
    excluded: bool  # the area is left out entirely; otherwise only spared
    removed: str  # slug
    added: str | None  # slug; None when nothing was put instead


@dataclass(frozen=True)
class TemplateDay:
    name: str
    exercises: tuple[TemplateExercise, ...]
    changes: tuple[Change, ...]


@dataclass(frozen=True)
class Template:
    name: str
    sets: int  # the target of the program
    reps_low: int
    reps_high: int
    progression: Progression
    days: tuple[TemplateDay, ...]


_A = "squat bench-press lat-pulldown romanian-deadlift cable-lateral-raise rope-pushdown db-curl"
_B = (
    "leg-press barbell-row incline-db-press lying-leg-curl face-pull hammer-curl "
    "standing-calf-raise"
)
_C = (
    "bulgarian-split-squat db-bench-press pull-ups hip-thrust db-lateral-raise "
    "overhead-rope-extension cable-crunch"
)
_UPPER_1 = (
    "bench-press barbell-row lat-pulldown db-shoulder-press cable-lateral-raise rope-pushdown "
    "db-curl"
)
_LOWER_1 = (
    "squat romanian-deadlift leg-press lying-leg-curl standing-calf-raise cable-crunch "
    "leg-extension"
)
_UPPER_2 = (
    "incline-db-press pull-ups cable-row db-lateral-raise face-pull overhead-rope-extension "
    "hammer-curl"
)
_LOWER_2 = (
    "hack-squat hip-thrust bulgarian-split-squat seated-leg-curl seated-calf-raise "
    "hanging-leg-raise leg-extension"
)

_TWO = ("Full Body, 2 дня", (("День А", _A), ("День Б", _B)))
_THREE = ("Full Body, 3 дня", (("День А", _A), ("День Б", _B), ("День В", _C)))
_SPLIT = (
    "Upper/Lower, 4 дня",
    (("Верх 1", _UPPER_1), ("Низ 1", _LOWER_1), ("Верх 2", _UPPER_2), ("Низ 2", _LOWER_2)),
)

# The compound exercises among those a template can hold.
COMPOUND = frozenset(
    (  # noqa: SIM905
        "squat bench-press lat-pulldown romanian-deadlift leg-press barbell-row "
        "incline-db-press bulgarian-split-squat db-bench-press pull-ups hip-thrust "
        "db-shoulder-press cable-row hack-squat machine-chest-press db-romanian-deadlift "
        "assisted-pull-ups goblet-squat machine-shoulder-press"
    ).split()
)
_PRESSES = frozenset(
    (  # noqa: SIM905
        "bench-press incline-db-press db-bench-press machine-chest-press db-shoulder-press "
        "machine-shoulder-press"
    ).split()
)
# A machine is easier to learn, and no bar can fall on the user.
_EASIER = {
    "squat": "leg-press",
    "bench-press": "machine-chest-press",
    "barbell-row": "cable-row",
    "romanian-deadlift": "db-romanian-deadlift",
    "pull-ups": "assisted-pull-ups",
    "bulgarian-split-squat": "goblet-squat",
    "db-shoulder-press": "machine-shoulder-press",
}
_NOT_WITH_SHOULDER = frozenset(
    ("db-shoulder-press", "machine-shoulder-press", "ohp", "upright-row")
)
# How many exercises a day holds by the time there is.
_BY_MINUTES = ((30, 4), (45, 5), (60, 6))
_MOST = 7


def _spare_back(slugs: list[str]) -> tuple[list[str], list[tuple[str, str | None]]]:
    curl = "seated-leg-curl" if "lying-leg-curl" in slugs else "lying-leg-curl"
    swaps = {
        "squat": "leg-press",
        "romanian-deadlift": curl,
        "db-romanian-deadlift": curl,
        "barbell-row": "cable-row",
    }
    return [swaps.get(s, s) for s in slugs], [(s, swaps[s]) for s in slugs if s in swaps]


def _spare_shoulder(slugs: list[str]) -> tuple[list[str], list[tuple[str, str | None]]]:
    pressed = bool(_PRESSES & set(slugs))
    kept = []
    pairs: list[tuple[str, str | None]] = []
    for s in slugs:
        if s == "overhead-rope-extension":
            kept.append("bar-pushdown")
            pairs.append((s, "bar-pushdown"))
        elif s in _NOT_WITH_SHOULDER or s.startswith("dips"):
            pairs.append((s, None))
        else:
            kept.append(s)
    # The outer rotators go with the days that press; a day of legs has no need.
    if pressed and "face-pull" not in kept:
        last = max((i for i, s in enumerate(kept) if s in COMPOUND), default=-1)
        kept.insert(last + 1, "face-pull")
    return kept, pairs


def _count(minutes: int | None) -> int:
    if minutes is None:
        return _BY_MINUTES[-1][1]
    return next((count for limit, count in _BY_MINUTES if minutes <= limit), _MOST)


def adapt_day(
    slugs: list[str],
    beginner: bool,
    areas: set[Area],
    excluded: Iterable[Area],
    library: Mapping[str, ExerciseEntity],
    minutes: int | None,
) -> tuple[list[str], list[Change]]:
    """The exercises of a day made fit for the level, the cautions and the time there is.

    The changes made for an area come with it: what was taken out and what took its place.
    """
    left_out = set(excluded)
    changes: list[Change] = []

    def note(area: Area, pairs: list[tuple[str, str | None]]) -> None:
        changes.extend(Change(area, False, old, new) for old, new in pairs)

    if beginner:
        slugs = [_EASIER.get(s, s) for s in slugs]
    # An area left out entirely is dealt with below, by the swap that takes the whole area.
    careful = areas - left_out
    if Area.SHOULDER in careful:
        slugs, pairs = _spare_shoulder(slugs)
        note(Area.SHOULDER, pairs)
    if Area.BACK in careful:
        slugs, pairs = _spare_back(slugs)
        note(Area.BACK, pairs)
    if Area.KNEE in careful and "bulgarian-split-squat" in slugs:
        slugs = ["leg-press" if s == "bulgarian-split-squat" else s for s in slugs]
        note(Area.KNEE, [("bulgarian-split-squat", "leg-press")])
    slugs, swaps = spare_excluded(slugs, left_out, library)
    changes.extend(Change(area, True, old, new) for area, old, new in swaps)
    return list(dict.fromkeys(slugs))[: _count(minutes)], changes


def build_program(
    profile: ProfileEntity,
    cautions: Iterable[Area],
    excluded: Iterable[Area],
    library: Mapping[str, ExerciseEntity],
) -> Template:
    """The program the answers lead to; unanswered questions take the middle road."""
    days_per_week = profile.days_per_week or 3
    name, days = _TWO if days_per_week <= 2 else _THREE if days_per_week == 3 else _SPLIT
    beginner = profile.experience == Experience.BEGINNER
    areas = set(cautions) | set(excluded)
    goal = profile.goal or Goal.MUSCLE
    progression = Progression.EVERY if beginner else Progression.REPS
    sets, low, high = (2, 10, 15) if goal == Goal.FITNESS else (3, 8, 12)

    def target(slug: str) -> TemplateExercise:
        if goal == Goal.STRENGTH and slug in COMPOUND:
            return TemplateExercise(slug, sets, 5, 8, progression, True)
        return TemplateExercise(slug, sets, low, high, progression, False)

    built = []
    for day_name, line in days:
        slugs, changes = adapt_day(
            line.split(), beginner, areas, excluded, library, profile.minutes
        )
        built.append(TemplateDay(day_name, tuple(target(s) for s in slugs), tuple(changes)))
    return Template(name, sets, low, high, progression, tuple(built))
