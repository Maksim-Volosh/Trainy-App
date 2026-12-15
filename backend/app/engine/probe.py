"""The first weight of a new exercise: a light start, then heavier sets until one fits.

Estimates from a light set with many repetitions are unreliable, and a beginner
misjudges what was left, so the weight grows in steps and the user decides.
"""

from dataclasses import dataclass
from decimal import Decimal

from app.engine.config import EngineConfig
from app.engine.plan import PlannedSet
from app.engine.sets import reserve_of, round_up_to_step
from app.engine.types import Code, Kind, Reason, Rule, SetFact, Target, WeightType


def light_weight(
    equipment: str, is_compound: bool, weight_type: WeightType, config: EngineConfig
) -> Decimal | None:
    """Deliberately easy, so that the first set is safe; None when nothing can be said."""
    if weight_type == WeightType.ASSISTED:
        return config.light_assisted
    if weight_type == WeightType.ADDED:
        return Decimal(0)
    if equipment == "dumbbell":
        return config.light_dumbbell
    if equipment == "smith":
        return config.light_compound
    if is_compound and equipment in ("barbell", "machine", "cable"):
        return config.light_compound
    if equipment == "barbell":
        return config.light_isolation
    if equipment in ("machine", "cable"):
        return config.light_stack_isolation
    return None


@dataclass(frozen=True)
class Probe:
    active: bool  # the working weight is still being looked for
    reason: Reason | None = None
    planned: tuple[PlannedSet, ...] | None = None  # None leaves the usual rows
    lighter: tuple[int, ...] = ()  # positions of the sets that turned out to be a warm-up


def probe(
    sets: tuple[SetFact, ...],
    target: Target,
    step: Decimal,
    is_compound: bool,
    config: EngineConfig,
) -> Probe:
    """Read the sets of a new exercise logged so far today."""
    worked = [(i, s) for i, s in enumerate(sets) if s.kind in (Kind.WORK, Kind.FAILURE)]
    offered: SetFact | None = None  # the easy set a heavier one was offered after
    for index, (position, done) in enumerate(worked):
        if done.reps < target.reps_low:
            offered = None
            continue
        if offered is not None and done.weight == offered.weight:
            return Probe(False)  # the user chose to stay
        reserve = reserve_of(done)
        if reserve is not None and reserve <= config.probe_found_reserve:
            lighter = tuple(i for i, s in enumerate(sets[:position]) if s.weight < done.weight)
            if not lighter:
                return Probe(False)
            left = max(0, target.sets - (len(worked) - 1 - index))
            reason = None
            if index == len(worked) - 1:
                reason = Reason(Rule.ADJUST, Code.PROBE_FOUND, done.weight)
            rows = (PlannedSet(done.weight, target.reps_low),) * left
            return Probe(False, reason, rows, lighter)
        if reserve is None and done.reps < target.reps_high + config.offer_extra_reps:
            return Probe(False)
        offered = done

    if not worked:
        return Probe(True)
    latest = worked[-1][1]
    if offered is None:
        return Probe(True)  # a miss: the ordinary step back applies
    count = config.probe_steps_compound if is_compound else config.probe_steps_isolation
    jump = max(count * step, abs(latest.weight) * config.probe_share)
    heavier = round_up_to_step(latest.weight + jump, step)
    reason = Reason(Rule.ADJUST, Code.PROBE_UP, heavier, {"from": str(latest.weight)})
    rows = (PlannedSet(latest.weight, target.reps_low),) * target.sets
    return Probe(True, reason, rows)
