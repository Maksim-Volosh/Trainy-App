"""How a logged session is read: which sets count and which weight they were done at."""

from collections import Counter
from dataclasses import replace
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal

from app.engine.config import IMPORT_WARMUP_SHARE
from app.engine.types import Kind, Scheme, Session, SetFact

# Steps finer than the library one, down to the smallest plate; and how far back to look.
_FINER_STEPS = (Decimal("2.5"), Decimal("1.25"))
_STEP_WORKOUTS = 10
# A weight with this many sets in the range, in one workout, is the user's own.
_OWN_SETS = 2


def round_to_step(weight: Decimal, step: Decimal) -> Decimal:
    return (weight / step).quantize(Decimal(1), rounding=ROUND_HALF_UP) * step


def round_up_to_step(weight: Decimal, step: Decimal) -> Decimal:
    """Towards the heavier side: less help for assisted exercises."""
    return (weight / step).quantize(Decimal(1), rounding=ROUND_CEILING) * step


def bold_weight(
    sets: list[SetFact],
    reps: int,
    left: int,
    cap: Decimal,
    step: Decimal,
    body: Decimal = Decimal(0),
) -> Decimal:
    """The weight the weakest of these sets says is good for `reps` with `left` in reserve.

    Epley's estimate counts the repetitions left as done; the jump is capped. With `body`, the
    weight is on top of the body (or help taken off it): the load is the two together.
    """
    estimate = min(
        (s.weight + body) * (1 + Decimal(s.reps + (reserve_of(s) or 0)) / 30) for s in sets
    )
    target = estimate / (1 + Decimal(reps + left) / 30)
    heaviest = max(s.weight for s in sets) + body
    limited = min(target, heaviest * (1 + cap)) - body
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


def _lowered_after(sets: list[SetFact], index: int, reps_low: int, reps_high: int | None) -> bool:
    """A set to failure after which the weight was lowered and a lighter set reached the range:
    the heavier weight was more than could be repeated, so it is not the one worked with.
    A failure at the top of the range is no sign of that."""
    fact = sets[index]
    if reps_high is not None and fact.reps >= reps_high:
        return False
    return fact.kind == Kind.FAILURE and any(
        later.weight < fact.weight and later.reps >= reps_low for later in sets[index + 1 :]
    )


def working_weight(
    session: Session, scheme: Scheme, reps_low: int, reps_high: int | None = None
) -> Decimal:
    """The heaviest weight of a pyramid; otherwise the heaviest one a set reached the range with,
    not counting a weight at which a set went to failure and was then lowered from.

    When no set did, the most used one.
    """
    weights = [s.weight for s in counted_sets(session)]
    if not weights:
        return Decimal(0)
    if scheme == Scheme.PYRAMID:
        return max(weights)
    sets = counted_sets(session)
    in_range = [
        s.weight
        for index, s in enumerate(sets)
        if s.reps >= reps_low and not _lowered_after(sets, index, reps_low, reps_high)
    ]
    # One set with a weight is a peak, not the weight the user works with.
    counts = Counter(in_range)
    own = [weight for weight, count in counts.items() if count >= _OWN_SETS]
    if own:
        return max(own)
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


def judged_sets(
    session: Session, scheme: Scheme, reps_low: int, reps_high: int | None = None
) -> list[SetFact]:
    """The sets the progression rules look at.

    A heavier set that reached the range, among the sets at the working weight, is more than
    a top set at it: it counts as one, so going heavier for a set never holds the weight back.
    """
    weight = working_weight(session, scheme, reps_low, reps_high)
    sets = counted_sets(session)
    judged = []
    for index, fact in enumerate(sets):
        if fact.weight == weight:
            judged.append(fact)
        elif (
            fact.weight > weight
            and fact.reps >= reps_low
            and not _lowered_after(sets, index, reps_low, reps_high)
        ):
            top = max(fact.reps, reps_high or fact.reps)
            judged.append(replace(fact, weight=weight, reps=top))
    return judged


def reserve_of(fact: SetFact) -> int | None:
    return 0 if fact.kind == Kind.FAILURE else fact.reps_in_reserve


def detect_scheme(session: Session) -> Scheme:
    """A pyramid ramps up through different weights to one or two heavy sets."""
    weights = [s.weight for s in counted_sets(session)]
    if not weights:
        return Scheme.STRAIGHT
    top = max(weights)
    first_top = weights.index(top)
    ramp = weights[: first_top + 1]
    is_pyramid = weights.count(top) <= 2 and len(set(ramp)) >= 3 and ramp == sorted(ramp)
    return Scheme.PYRAMID if is_pyramid else Scheme.STRAIGHT


DROP_REPS = 2
_COMPARED_SETS = 2


def dropped_on_last_set(
    session: Session, scheme: Scheme, reps_low: int, reps_high: int | None = None
) -> bool:
    """The last set at the working weight has at least two repetitions fewer than each of the
    two before it: tiredness, not weight, is what stops it."""
    sets = judged_sets(session, scheme, reps_low, reps_high)
    if len(sets) < _COMPARED_SETS + 1:
        return False
    before = [s.reps for s in sets[-_COMPARED_SETS - 1 : -1]]
    return sets[-1].reps <= min(before) - DROP_REPS
