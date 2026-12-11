"""How a logged session is read: which sets count and which weight they were done at."""

from collections import Counter
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal

from app.engine.config import IMPORT_WARMUP_SHARE
from app.engine.types import Kind, Scheme, Session, SetFact

# Steps finer than the library one, down to the smallest plate; and how far back to look.
_FINER_STEPS = (Decimal("2.5"), Decimal("1.25"))
_STEP_WORKOUTS = 10


def round_to_step(weight: Decimal, step: Decimal) -> Decimal:
    return (weight / step).quantize(Decimal(1), rounding=ROUND_HALF_UP) * step


def round_up_to_step(weight: Decimal, step: Decimal) -> Decimal:
    """Towards the heavier side: less help for assisted exercises."""
    return (weight / step).quantize(Decimal(1), rounding=ROUND_CEILING) * step


def bold_weight(sets: list[SetFact], reps: int, left: int, cap: Decimal, step: Decimal) -> Decimal:
    """The weight the weakest of these sets says is good for `reps` with `left` in reserve.

    Epley's estimate counts the repetitions left as done; the jump is capped.
    """
    estimate = min(s.weight * (1 + Decimal(s.reps + (reserve_of(s) or 0)) / 30) for s in sets)
    target = estimate / (1 + Decimal(reps + left) / 30)
    heaviest = max(s.weight for s in sets)
    limited = min(target, heaviest * (1 + cap))
    return (limited / step).quantize(Decimal(1), rounding=ROUND_FLOOR) * step


def counted(sets: tuple[SetFact, ...]) -> list[SetFact]:
    return [s for s in sets if s.kind in (Kind.WORK, Kind.FAILURE)]


def counted_sets(session: Session) -> list[SetFact]:
    sets = counted(session.sets)
    if not session.imported or not sets:
        return sets
    heaviest = max(s.weight for s in sets)
    if heaviest <= 0:
        return sets
    return [s for s in sets if s.weight >= heaviest * IMPORT_WARMUP_SHARE]


def working_weight(session: Session, scheme: Scheme, reps_low: int) -> Decimal:
    """The heaviest weight of a pyramid; otherwise the heaviest one a set reached the range with.

    When no set did, the most used one.
    """
    weights = [s.weight for s in counted_sets(session)]
    if scheme == Scheme.PYRAMID:
        return max(weights)
    in_range = [s.weight for s in counted_sets(session) if s.reps >= reps_low]
    if in_range:
        return max(in_range)
    counts = Counter(weights)
    return max(counts, key=lambda weight: (counts[weight], weight))


def observed_step(history: tuple[Session, ...], step: Decimal) -> Decimal:
    """The coarsest step, no coarser than `step`, that gives every weight lately used."""
    weights = {f.weight for s in history[-_STEP_WORKOUTS:] for f in counted_sets(s)}
    for finer in (step, *_FINER_STEPS):
        if finer <= step and all(weight % finer == 0 for weight in weights):
            return finer
    return step


def judged_sets(session: Session, scheme: Scheme, reps_low: int) -> list[SetFact]:
    """The sets the progression rules look at."""
    weight = working_weight(session, scheme, reps_low)
    return [s for s in counted_sets(session) if s.weight == weight]


def reserve_of(fact: SetFact) -> int | None:
    return 0 if fact.kind == Kind.FAILURE else fact.reps_in_reserve


def detect_scheme(session: Session) -> Scheme:
    """A pyramid ramps up through different weights to one or two heavy sets."""
    weights = [s.weight for s in counted_sets(session)]
    top = max(weights)
    first_top = weights.index(top)
    ramp = weights[: first_top + 1]
    is_pyramid = weights.count(top) <= 2 and len(set(ramp)) >= 3 and ramp == sorted(ramp)
    return Scheme.PYRAMID if is_pyramid else Scheme.STRAIGHT


def is_ladder(session: Session, scheme: Scheme, reps_low: int, sets: int) -> bool:
    """Ramping up to the working weight, so that few sets are done with it."""
    weight = working_weight(session, scheme, reps_low)
    done = [s.weight for s in counted_sets(session)]
    lighter = {w for w in done if w < weight}
    return len(lighter) >= 2 or (bool(lighter) and done.count(weight) < sets - 1)
