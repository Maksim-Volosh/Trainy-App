"""The sets still to do in a running workout, filled in so that one tap records them."""

from dataclasses import dataclass
from decimal import ROUND_CEILING, Decimal

from app.engine.config import EngineConfig
from app.engine.sets import counted, counted_sets, round_to_step
from app.engine.types import (
    Code,
    Kind,
    Reason,
    Scheme,
    Session,
    SetFact,
    Suggestion,
    WeightType,
)


@dataclass(frozen=True)
class PlannedSet:
    weight: Decimal | None  # None until the user picks the first weight
    reps: int
    kind: Kind = Kind.WORK
    open_to: int | None = None  # the open last set: this many or more, up to it


def _even_sets(
    suggestion: Suggestion, done: list[SetFact], adjustment: Reason | None
) -> tuple[PlannedSet, ...]:
    """The sets still to do by the even targets."""
    targets = suggestion.targets
    assert targets is not None
    low = suggestion.reps_low
    weight = suggestion.weight
    wanted = list(targets.reps)
    if done:
        latest = done[-1]
        kept = adjustment is not None and adjustment.code == Code.GOAL_KEPT
        if adjustment is not None and adjustment.code == Code.TOO_HEAVY:
            weight, wanted = adjustment.weight, [low] * len(wanted)
        elif latest.weight != weight and not kept:
            weight, wanted = latest.weight, [low] * len(wanted)
        elif not kept and len(done) <= len(wanted) and latest.reps < wanted[len(done) - 1]:
            # A harder day: the sets that follow are evened out to what was done.
            wanted = [max(low, min(reps, latest.reps)) for reps in wanted]
    last = len(wanted) - 1
    return tuple(
        PlannedSet(
            weight,
            reps,
            open_to=targets.ceiling if targets.open_last and index == last else None,
        )
        for index, reps in enumerate(wanted)
        if index >= len(done)
    )


def warmup_sets(
    weight: Decimal | None,
    step: Decimal,
    done: tuple[SetFact, ...],
    config: EngineConfig,
    *,
    scheme: Scheme = Scheme.STRAIGHT,
) -> tuple[PlannedSet, ...]:
    """Light sets before the first working one, as shares of the working weight.

    Only worth it with a real weight; the caller decides whether the muscles are warm.
    The lead-ins of a pyramid are its warm-up already.
    """
    if (
        scheme == Scheme.PYRAMID
        or weight is None
        or weight < config.warmup_min_weight
        or counted(done)
    ):
        return ()
    plan: list[PlannedSet] = []
    for share, reps in config.warmups:
        light = round_to_step(weight * share, step)
        if 0 < light < weight and all(p.weight != light for p in plan):
            plan.append(PlannedSet(light, reps, Kind.WARMUP))
    warmed = sum(1 for s in done if s.kind == Kind.WARMUP)
    return tuple(plan[warmed:])


def remaining_sets(
    suggestion: Suggestion,
    previous: Session | None,
    done: tuple[SetFact, ...],
    adjustment: Reason | None,
) -> tuple[PlannedSet, ...]:
    done_sets = counted(done)
    if suggestion.targets is not None:
        return _even_sets(suggestion, done_sets, adjustment)
    low = suggestion.reps_low
    # What was done with this weight last time; reps above the range are kept.
    before = counted_sets(previous) if previous else []
    same = [max(s.reps, low) for s in before if s.weight == suggestion.weight]

    # While the repetitions are being brought up to the top, the plan shows that goal.
    goals = (
        Code.ADD_REPS,
        Code.SETS_SHORT,
        Code.PROVEN,
        Code.SECURE_FIRST,
        Code.LONG_GAP_HOLD,
        Code.LONG_GAP_EASE,
    )
    reaching = suggestion.main in (*goals, Code.OFF_RANGE) and any(
        r.code in goals for r in suggestion.reasons
    )
    goal = suggestion.reps_high

    def last_time(index: int) -> PlannedSet:
        reps = same[min(index, len(same) - 1)] if same else low
        return PlannedSet(suggestion.weight, goal if reaching else reps)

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
    if adjustment is not None and adjustment.code == Code.GOAL_KEPT:
        return tuple(left)  # a lighter set was easy: the advised weight and goal stand
    # The next sets repeat the one just done, with the weight the user chose for it.
    latest = done_sets[-1]
    same_weight = latest.weight == suggestion.weight
    reps = goal if reaching and same_weight else max(latest.reps, low)
    next_set = PlannedSet(latest.weight, reps)
    # In a pyramid only a heavy set says something about the heavy ones.
    heavy_done = suggestion.weight is not None and latest.weight >= suggestion.weight
    if suggestion.scheme == Scheme.STRAIGHT or heavy_done:
        return tuple(next_set for _ in left)
    return tuple(left)


def lighter_weight(
    weight: Decimal,
    step: Decimal,
    weight_type: WeightType,
    config: EngineConfig,
    share: Decimal | None = None,
) -> Decimal | None:
    """A share lighter, rounded up to the step; None when there is nothing lighter.

    A negative weight is help from a machine: more of it is easier.
    """
    eased = weight - abs(weight) * (config.pain_lighter if share is None else share)
    new = (eased / step).to_integral_value(ROUND_CEILING) * step
    if new >= weight:
        new = weight - step
    if weight_type != WeightType.ASSISTED and weight > 0:
        floor = Decimal(0) if weight_type == WeightType.ADDED else step
        new = max(new, floor)
    return new if new < weight else None
