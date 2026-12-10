from decimal import Decimal
from enum import StrEnum

from app.engine.config import EngineConfig
from app.engine.rules import CHAIN, Draft
from app.engine.sets import (
    counted_sets,
    detect_scheme,
    reserve_of,
    round_to_step,
    working_weight,
)
from app.engine.types import (
    Code,
    Facts,
    Flag,
    Kind,
    LeadIn,
    Reason,
    Rule,
    Scheme,
    Session,
    SetFact,
    Suggestion,
    Target,
)


class Outcome(StrEnum):
    ACCEPTED = "accepted"
    UP = "up"
    DOWN = "down"
    SKIPPED = "skipped"


def default_target(history: tuple[Session, ...], is_compound: bool, config: EngineConfig) -> Target:
    """The target when no program sets one: the scheme follows the last workout."""
    sessions = [s for s in history if counted_sets(s)]
    scheme = detect_scheme(sessions[-1]) if sessions else Scheme.STRAIGHT
    if scheme == Scheme.PYRAMID:
        low, high = config.heavy_reps
    else:
        low, high = config.compound_reps if is_compound else config.isolation_reps
    return Target(scheme=scheme, sets=config.sets, reps_low=low, reps_high=high)


def suggest(facts: Facts, config: EngineConfig) -> Suggestion:
    target = facts.target
    history = tuple(s for s in facts.history if counted_sets(s))
    if not history:
        return Suggestion(
            weight=None,
            reps_low=target.reps_low,
            reps_high=target.reps_high,
            sets=target.sets,
            scheme=target.scheme,
            lead_ins=(),
            reasons=(Reason(Rule.FIRST_TIME, Code.FIRST_TIME, None),),
            flags=(Flag.LOW_DATA,),
        )

    facts = Facts(
        history=history,
        target=target,
        step=facts.step,
        today=facts.today,
        break_reason=facts.break_reason,
        addons=facts.addons,
        muscle_days=facts.muscle_days,
    )
    draft = Draft(weight=working_weight(history[-1], target.scheme))
    for rule in CHAIN:
        draft = rule(draft, facts, config)

    lead_ins: tuple[LeadIn, ...] = ()
    if target.scheme == Scheme.PYRAMID and draft.weight > 0:
        # At least one heavy set; the lead-ins closest to it stay longest.
        count = max(0, min(len(config.lead_ins), target.sets - 1))
        lead_ins = tuple(
            LeadIn(round_to_step(draft.weight * share, facts.step), reps)
            for share, reps in config.lead_ins[len(config.lead_ins) - count :]
        )
    return Suggestion(
        weight=draft.weight,
        reps_low=target.reps_low,
        reps_high=target.reps_high,
        sets=target.sets,
        scheme=target.scheme,
        lead_ins=lead_ins,
        reasons=draft.reasons,
        flags=draft.flags,
    )


def adjust_during_workout(
    done: SetFact, target: Target, step: Decimal, config: EngineConfig
) -> Reason | None:
    """Rule 7: the failure rule applied to a single set.

    TOO_HEAVY means the next sets get the new weight; OFFER_MORE is only a proposal.
    """
    reserve = reserve_of(done)
    missed = done.reps < target.reps_low
    gave_out = done.kind == Kind.FAILURE and done.reps < target.reps_high
    if missed or gave_out:
        return Reason(
            Rule.ADJUST,
            Code.TOO_HEAVY,
            done.weight - step,
            {"low": str(target.reps_low), "high": str(target.reps_high)},
        )
    easy = reserve is not None and reserve >= config.very_easy_reps_in_reserve
    if easy or done.reps >= target.reps_high + config.offer_extra_reps:
        return Reason(Rule.ADJUST, Code.OFFER_MORE, done.weight + step, {"step": str(step)})
    return None


def classify_outcome(suggested: Decimal | None, done: tuple[SetFact, ...]) -> Outcome:
    """What the user did with the suggested weight, for the journal."""
    used = [s.weight for s in done if s.kind in (Kind.WORK, Kind.FAILURE)]
    if not used or suggested is None:
        return Outcome.SKIPPED
    if max(used) == suggested:
        return Outcome.ACCEPTED
    return Outcome.UP if max(used) > suggested else Outcome.DOWN


def overachieved(suggested: Suggestion, done: tuple[SetFact, ...], easy_reserve: int) -> bool:
    """Clearly more than suggested: a heavier set, or extra reps with some left over."""
    counted = [s for s in done if s.kind in (Kind.WORK, Kind.FAILURE)]
    if suggested.weight is None:
        return False
    return any(
        s.weight > suggested.weight
        or (s.reps > suggested.reps_high and (reserve_of(s) or 0) >= easy_reserve)
        for s in counted
    )
