"""The rule chain: base, reserve, failure, break. Each rule looks at the facts and either
leaves the draft alone or changes the weight and says why."""

from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from itertools import pairwise

from app.engine.config import EngineConfig
from app.engine.sets import judged_sets, reserve_of, round_to_step, working_weight
from app.engine.types import (
    BreakReason,
    Code,
    Facts,
    Flag,
    Progression,
    Reason,
    Rule,
    Session,
)


@dataclass(frozen=True)
class Draft:
    weight: Decimal
    reasons: tuple[Reason, ...] = ()
    flags: tuple[Flag, ...] = ()

    def explain(self, rule: Rule, code: Code, weight: Decimal, **params: object) -> Draft:
        reason = Reason(rule, code, weight, {key: str(value) for key, value in params.items()})
        return replace(self, weight=weight, reasons=(*self.reasons, reason))


def _missed(session: Session, facts: Facts) -> bool:
    sets = judged_sets(session, facts.target.scheme)
    return any(s.reps < facts.target.reps_low for s in sets)


def apply_double_progression(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    last = facts.history[-1]
    sets = judged_sets(last, facts.target.scheme)
    if facts.target.progression == Progression.EVERY:
        if _missed(last, facts):
            return draft  # the failure rule explains what happens next
        return draft.explain(
            Rule.DOUBLE_PROGRESSION, Code.ALL_DONE, draft.weight + facts.step, step=facts.step
        )
    high = facts.target.reps_high
    if all(s.reps >= high for s in sets):
        # Every set at the top and none weaker than the one before: room for two steps,
        # unless that is more than a small share of the weight.
        steady = len(sets) > 1 and all(b.reps >= a.reps for a, b in pairwise(sets))
        double = facts.step * 2
        if steady and double <= abs(draft.weight) * config.steady_cap:
            return draft.explain(
                Rule.DOUBLE_PROGRESSION,
                Code.TOP_STEADY,
                draft.weight + double,
                top=high,
                step=double,
            )
        return draft.explain(
            Rule.DOUBLE_PROGRESSION,
            Code.TOP_REACHED,
            draft.weight + facts.step,
            top=high,
            step=facts.step,
        )
    return draft.explain(Rule.DOUBLE_PROGRESSION, Code.ADD_REPS, draft.weight, top=high)


def apply_reserve(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    if not facts.addons.reserve:
        return draft
    sets = judged_sets(facts.history[-1], facts.target.scheme)
    # Not every set has to be marked, but the last one has to be.
    if reserve_of(sets[-1]) is None:
        return draft
    reserves = [value for s in sets if (value := reserve_of(s)) is not None]
    target = facts.target
    last_weight = working_weight(facts.history[-1], target.scheme)
    enough = target.reps_high if target.progression == Progression.REPS else target.reps_low
    if all(s.reps >= enough for s in sets) and all(v == 0 for v in reserves):
        return draft.explain(Rule.RESERVE, Code.LIMIT_REACHED, last_weight)
    middle = (target.reps_low + target.reps_high) / 2
    easy = all(v >= config.easy_reps_in_reserve for v in reserves)
    if easy and all(s.reps >= middle for s in sets) and draft.weight == last_weight:
        return draft.explain(Rule.RESERVE, Code.TOO_EASY, last_weight + facts.step, step=facts.step)
    return draft


def apply_failure(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    last = facts.history[-1]
    if not _missed(last, facts):
        return draft
    scheme = facts.target.scheme
    weight = working_weight(last, scheme)
    low = facts.target.reps_low
    previous = facts.history[-2] if len(facts.history) > 1 else None
    twice = (
        previous is not None
        and working_weight(previous, scheme) == weight
        and _missed(previous, facts)
    )
    if not twice:
        return draft.explain(Rule.FAILURE, Code.MISSED_ONCE, weight, low=low)
    lighter = [w for s in reversed(facts.history) if (w := working_weight(s, scheme)) < weight]
    back = lighter[0] if lighter else weight - facts.step
    return draft.explain(Rule.FAILURE, Code.MISSED_TWICE, back, low=low)


def rest_of_muscles(muscle_days: tuple[date, ...], start: date, end: date) -> int:
    """The longest time the muscles went without load between two days.

    Doing other exercises for the same muscles is not a break from it.
    """
    days = [start, *(day for day in muscle_days if start < day < end), end]
    return max((later - earlier).days for earlier, later in pairwise(days))


def _find_break(facts: Facts, config: EngineConfig) -> int | None:
    """Index of the first workout after the latest break."""
    history = facts.history
    for index in range(len(history) - 1, 0, -1):
        rest = rest_of_muscles(facts.muscle_days, history[index - 1].day, history[index].day)
        if rest >= config.break_days:
            return index
    return None


def _apply_return(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    """Until the weight from before the break is back, doing all sets is enough to add."""
    index = _find_break(facts, config)
    if index is None or len(facts.history) - index > config.return_workouts:
        return draft
    scheme = facts.target.scheme
    before = working_weight(facts.history[index - 1], scheme)
    if any(working_weight(s, scheme) >= before for s in facts.history[index:]):
        return draft
    last = facts.history[-1]
    weight = working_weight(last, scheme)
    if _missed(last, facts) or draft.weight > weight:
        return draft
    return draft.explain(
        Rule.BREAK, Code.RETURNING, min(weight + facts.step, before), before=before
    )


def apply_break(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    if not facts.addons.breaks:
        return draft
    last = facts.history[-1]
    pause = rest_of_muscles(facts.muscle_days, last.day, facts.today)
    unwell = facts.break_reason in (BreakReason.SICK, BreakReason.INJURY)
    if unwell and config.short_break_days <= pause < config.break_days:
        weight = min(draft.weight, working_weight(last, facts.target.scheme))
        if facts.break_reason == BreakReason.SICK:
            return draft.explain(Rule.BREAK, Code.SHORT_SICK, weight, days=pause)
        draft = replace(draft, flags=(*draft.flags, Flag.INJURY))
        draft = draft.explain(Rule.BREAK, Code.SHORT_INJURY, weight, days=pause)
        return draft.explain(Rule.BREAK, Code.INJURY_WARNING, weight)
    exercise_days = (facts.today - last.day).days
    last_weight = working_weight(last, facts.target.scheme)
    if pause < (config.break_days if unwell else config.muscle_break_days):
        if exercise_days < config.exercise_break_days:
            return _apply_return(draft, facts, config)
        # The exercise was only rotated out: nothing to reduce, but no reason to add.
        if draft.weight <= last_weight:
            return draft
        return draft.explain(Rule.BREAK, Code.ROTATION_HOLD, last_weight, days=exercise_days)

    level = max((b for b in config.breaks if pause >= b.days), key=lambda b: b.days, default=None)
    reason = facts.break_reason
    if level is None:
        percent = Decimal(0)
    elif reason == BreakReason.SICK:
        percent = level.sick
    elif reason == BreakReason.INJURY:
        percent = level.injury
    else:
        percent = level.rest

    draft = replace(draft, flags=(*draft.flags, Flag.AFTER_BREAK))
    # Subtracting the size of the weight also means more help for assisted exercises.
    reduced = round_to_step(last_weight - abs(last_weight) * percent / 100, facts.step)
    weight = min(draft.weight, reduced if percent else last_weight)
    code = Code.BREAK_REDUCE if weight < last_weight else Code.BREAK_HOLD
    draft = draft.explain(Rule.BREAK, code, weight, days=pause, percent=percent)
    if reason == BreakReason.INJURY:
        draft = replace(draft, flags=(*draft.flags, Flag.INJURY))
        draft = draft.explain(Rule.BREAK, Code.INJURY_WARNING, weight)
    return draft


# The order is fixed: a new rule is added to the chain without touching the others.
CHAIN = (apply_double_progression, apply_reserve, apply_failure, apply_break)
