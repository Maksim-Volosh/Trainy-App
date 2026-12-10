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
    if suggestion.scheme == Scheme.PYRAMID and suggestion.lead_ins:
        assert suggestion.weight is not None
        plan = [PlannedSet(lead.weight, lead.reps) for lead in suggestion.lead_ins]
        heavy = PlannedSet(suggestion.weight, suggestion.reps_low)
        plan += [heavy] * max(1, suggestion.sets - len(plan))
    else:
        before = counted_sets(previous) if previous else []
        plan = []
        for index in range(suggestion.sets):
            reps = suggestion.reps_low
            if index < len(before) and before[index].weight == suggestion.weight:
                # Same weight as last time: start from what was done then.
                reps = min(max(before[index].reps, suggestion.reps_low), suggestion.reps_high)
            plan.append(PlannedSet(suggestion.weight, reps))
    left = plan[len(done_sets) :]
    if not left:
        return ()

    weight: Decimal | None = None
    if adjustment is not None and adjustment.code == Code.TOO_HEAVY:
        weight = adjustment.weight
    elif done_sets and suggestion.scheme == Scheme.STRAIGHT:
        # The user may have chosen another weight; the next sets follow it.
        weight = done_sets[-1].weight
    if weight is None:
        return tuple(left)
    return tuple(PlannedSet(weight, s.reps) for s in left)
