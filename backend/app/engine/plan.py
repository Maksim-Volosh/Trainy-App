"""The sets still to do in a running workout, filled in so that one tap records them."""

from dataclasses import dataclass
from decimal import Decimal

from app.engine.sets import counted, counted_sets
from app.engine.types import Code, Reason, Scheme, Session, SetFact, Suggestion


@dataclass(frozen=True)
class PlannedSet:
    weight: Decimal | None  # None until the user picks the first weight
    reps: int


def remaining_sets(
    suggestion: Suggestion,
    previous: Session | None,
    done: tuple[SetFact, ...],
    adjustment: Reason | None,
) -> tuple[PlannedSet, ...]:
    done_sets = counted(done)
    low = suggestion.reps_low
    # What was done with this weight last time; reps above the range are kept.
    before = counted_sets(previous) if previous else []
    same = [max(s.reps, low) for s in before if s.weight == suggestion.weight]

    def last_time(index: int) -> PlannedSet:
        return PlannedSet(suggestion.weight, same[min(index, len(same) - 1)] if same else low)

    if suggestion.scheme == Scheme.PYRAMID and suggestion.lead_ins:
        plan = [PlannedSet(lead.weight, lead.reps) for lead in suggestion.lead_ins]
        plan += [last_time(i) for i in range(max(1, suggestion.sets - len(plan)))]
    else:
        plan = [last_time(i) for i in range(suggestion.sets)]
    left = plan[len(done_sets) :]
    if not left:
        return ()

    if adjustment is not None and adjustment.code == Code.TOO_HEAVY:
        return tuple(PlannedSet(adjustment.weight, low) for _ in left)
    if not done_sets:
        return tuple(left)
    # The next sets repeat the one just done, with the weight the user chose for it.
    latest = done_sets[-1]
    next_set = PlannedSet(latest.weight, max(latest.reps, low))
    # In a pyramid only a heavy set says something about the heavy ones.
    heavy_done = suggestion.weight is not None and latest.weight >= suggestion.weight
    if suggestion.scheme == Scheme.STRAIGHT or heavy_done:
        return tuple(next_set for _ in left)
    return tuple(left)
