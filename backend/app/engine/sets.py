"""How a logged session is read: which sets count and which weight they were done at."""

from collections import Counter
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal

from app.engine.config import IMPORT_WARMUP_SHARE
from app.engine.types import Kind, Scheme, Session, SetFact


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


def working_weight(session: Session, scheme: Scheme) -> Decimal:
    """The heaviest weight of a pyramid; otherwise the most used one.

    Imported histories have warm-ups marked as work, so lighter sets must not count.
    """
    weights = [s.weight for s in counted_sets(session)]
    if scheme == Scheme.PYRAMID:
        return max(weights)
    counts = Counter(weights)
    return max(counts, key=lambda weight: (counts[weight], weight))


def judged_sets(session: Session, scheme: Scheme) -> list[SetFact]:
    """The sets the progression rules look at."""
    weight = working_weight(session, scheme)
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
