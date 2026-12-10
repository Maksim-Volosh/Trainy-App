"""How a logged session is read: which sets count and which weight they were done at."""

from collections import Counter
from decimal import ROUND_HALF_UP, Decimal

from app.engine.types import Kind, Scheme, Session, SetFact


def round_to_step(weight: Decimal, step: Decimal) -> Decimal:
    return (weight / step).quantize(Decimal(1), rounding=ROUND_HALF_UP) * step


def counted(sets: tuple[SetFact, ...]) -> list[SetFact]:
    return [s for s in sets if s.kind in (Kind.WORK, Kind.FAILURE)]


def counted_sets(session: Session) -> list[SetFact]:
    return counted(session.sets)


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
