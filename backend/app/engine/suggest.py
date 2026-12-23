from dataclasses import dataclass, replace
from datetime import date
from decimal import ROUND_FLOOR, Decimal
from enum import StrEnum
from itertools import pairwise

from app.engine.config import EngineConfig
from app.engine.records import estimate_max
from app.engine.rules import (
    BASE,
    LIMITS,
    Draft,
    apply_break,
    apply_light_week,
    body_under,
    is_big_step,
    missed,
    rest_of_muscles,
)
from app.engine.sets import (
    bold_weight,
    counted_sets,
    detect_scheme,
    judged_sets,
    reserve_of,
    round_to_step,
    working_weight,
)
from app.engine.targets import set_targets
from app.engine.types import (
    BreakReason,
    Choice,
    Code,
    Facts,
    Flag,
    Kind,
    LeadIn,
    Option,
    Progression,
    Reason,
    Rule,
    Scheme,
    Session,
    SetFact,
    SetTargets,
    Suggestion,
    Target,
    TargetMode,
    WeightType,
)

_UNWELL = (BreakReason.SICK, BreakReason.INJURY)
# Said even when the weight would not have changed: the user must know to be careful.
_CAUTIONS = (Code.SHORT_SICK, Code.SHORT_INJURY, Code.PAIN_HOLD)
# So is a pause from which the user usually comes back without losses.
_ALWAYS_SAID = (*_CAUTIONS, Code.BREAK_REDUCE_PERSONAL, Code.LONG_GAP_HOLD, Code.LONG_GAP_EASE)
# Limits that do not make the weight lighter than progression would.
_NOT_HOLDS = (Code.RETURNING, Code.NO_HELP)
# Weight added by progression: a light week starts from the weight before it.
_ADDED = (Code.TOP_REACHED, Code.ALL_DONE, Code.TOO_EASY, Code.FAR_ABOVE)


class Outcome(StrEnum):
    ACCEPTED = "accepted"
    UP = "up"
    DOWN = "down"
    SKIPPED = "skipped"


def default_target(
    history: tuple[Session, ...],
    is_compound: bool,
    program_scheme: Scheme | None,
    config: EngineConfig,
) -> Target:
    """The target of an exercise the program does not have.

    The scheme is the one the active program sets for its exercises; without a program it
    follows the last workout.
    """
    sessions = [s for s in history if counted_sets(s)]
    if program_scheme is not None:
        scheme = program_scheme
    else:
        scheme = detect_scheme(sessions[-1]) if sessions else Scheme.STRAIGHT
    if scheme == Scheme.PYRAMID:
        low, high = config.heavy_reps
    else:
        low, high = config.compound_reps if is_compound else config.isolation_reps
    return Target(scheme=scheme, sets=config.sets, reps_low=low, reps_high=high)


def _middle(target: Target) -> int:
    return (target.reps_low + target.reps_high) // 2


def is_familiar(weight: Decimal, facts: Facts, config: EngineConfig) -> bool:
    """Whether this weight, or a heavier one, can be taken as one the user still has."""
    if facts.break_reason in _UNWELL:
        return False
    for session in reversed(facts.history):
        if (facts.today - session.day).days > config.familiar_days:
            break
        done = [s for s in counted_sets(session) if s.weight >= weight]
        if done and all(s.reps >= facts.target.reps_low for s in done):
            rest = rest_of_muscles(facts.muscle_days, session.day, facts.today)
            unwell = any(session.day < day <= facts.today for day in facts.unwell_days)
            return rest < config.breaks[0].days and not unwell
    return False


def _taken_targets(targets: SetTargets | None, low: int) -> SetTargets | None:
    """A weight just taken has nothing to build a goal from."""
    if targets is None:
        return None
    return replace(
        targets,
        mode=TargetMode.NEW,
        reps=(low,) * len(targets.reps),
        goal=None,
        best=None,
        basis=(),
        lowered=False,
        filled=False,
        stale=0,
        stalled=0,
        near_top=False,
        short_sets=None,
        short_best=None,
    )


def with_taken_weight(suggestion: Suggestion, done: tuple[SetFact, ...]) -> Suggestion:
    """The user took the weight instead of more repetitions: the usual range is back."""
    for option in suggestion.options:
        if option.choice not in (Choice.WEIGHT, Choice.STUCK) or option.reps_high is None:
            continue
        if any(s.weight >= option.weight for s in done if s.kind in (Kind.WORK, Kind.FAILURE)):
            taken = Reason(Rule.DOUBLE_PROGRESSION, Code.TOOK_WEIGHT, option.weight)
            return replace(
                suggestion,
                weight=option.weight,
                reps_high=option.reps_high,
                reasons=(*suggestion.reasons, taken),
                options=(),
                main=Code.TOOK_WEIGHT,
                would_be=None,
                limit=None,
                targets=_taken_targets(suggestion.targets, suggestion.reps_low),
            )
    return suggestion


def _choose(
    draft: Draft, facts: Facts, config: EngineConfig
) -> tuple[Draft, int, tuple[Option, ...]]:
    """When more weight is due: repetitions first for a big step, or a bolder jump.

    Returns the draft, the top of the repetitions and the other weights on offer.
    """
    target = facts.target
    last = facts.history[-1]
    last_weight = working_weight(last, target.scheme, target.reps_low, target.reps_high)
    if draft.weight <= last_weight:
        return draft, target.reps_high, ()
    sets = judged_sets(last, target.scheme, target.reps_low, target.reps_high)

    body = body_under(facts.weight_type, facts.body)
    top = target.reps_high
    if target.progression == Progression.REPS:
        top += config.big_step_extra_reps
    if (
        is_big_step(facts.step, last_weight + body, config)
        and not all(s.reps >= top for s in sets)
        and not is_familiar(draft.weight, facts, config)
    ):
        heavier = Option(Choice.WEIGHT, draft.weight, target.reps_high)
        params: dict[str, object] = {"top": top, "step": facts.step}
        if last_weight:
            params["percent"] = round(facts.step * 100 / abs(last_weight))
        draft = draft.explain(Rule.DOUBLE_PROGRESSION, Code.MORE_REPS, last_weight, **params)
        return draft, top, (heavier,)

    far = all(s.reps >= target.reps_high + config.far_above_reps for s in sets)
    if far and last_weight + body > 0:
        jump = bold_weight(
            sets, _middle(target), config.bold_reserve, config.far_above_cap, facts.step, body
        )
        # A light weight rounds +15 % down to a step: the jump is two steps at least.
        jump = max(jump, last_weight + 2 * facts.step)
        if facts.weight_type == WeightType.ASSISTED:
            jump = min(jump, Decimal(0))  # no help at all is as far as help goes
        if jump > draft.weight:
            careful = Option(Choice.CAREFUL, jump - facts.step)
            reps = min(s.reps for s in sets)
            draft = draft.explain(Rule.DOUBLE_PROGRESSION, Code.FAR_ABOVE, jump, reps=reps)
            return draft, target.reps_high, (careful,)

    clearly_easy = all(s.reps >= target.reps_high + config.offer_extra_reps for s in sets) or (
        facts.addons.reserve
        and all(s.reps >= _middle(target) for s in sets)
        and all((reserve_of(s) or 0) >= config.easy_reps_in_reserve for s in sets)
    )
    if not clearly_easy or last_weight + body <= 0:
        return draft, target.reps_high, ()
    bold = bold_weight(
        sets, _middle(target), config.bold_reserve, config.bold_cap, facts.step, body
    )
    if bold <= draft.weight:
        return draft, target.reps_high, ()
    # The user's own word makes the bolder jump the suggestion; the usual one stays on offer.
    if facts.felt_easier_last:
        careful = Option(Choice.CAREFUL, draft.weight)
        draft = draft.explain(Rule.DOUBLE_PROGRESSION, Code.BOLD_BY_ANSWER, bold)
        return draft, target.reps_high, (careful,)
    return draft, target.reps_high, (Option(Choice.BOLD, bold),)


@dataclass(frozen=True)
class _OffRange:
    heavy: SetFact  # the best of the sets that fell short of the range
    usual: tuple[SetFact, ...]  # the sets at the latest weight done within the range


def _find_off_range(facts: Facts) -> _OffRange | None:
    """A working weight far above the usual one that never reached the range.

    One step above with a repetition short is an ordinary miss and is not meant.
    """
    low, high = facts.target.reps_low, facts.target.reps_high
    if facts.target.scheme == Scheme.PYRAMID:
        return None  # its lighter sets lead up to the heavy one: a miss there is a miss
    heavy = judged_sets(facts.history[-1], facts.target.scheme, low, high)
    weight = heavy[0].weight
    if weight <= 0 or any(s.reps >= low for s in heavy):
        return None
    # The same weight falling short twice running is for the failure rule.
    if len(facts.history) > 1:
        before = judged_sets(facts.history[-2], facts.target.scheme, low, high)
        if before[0].weight == weight and any(s.reps < low for s in before):
            return None
    for session in reversed(facts.history):
        within = [s.weight for s in counted_sets(session) if s.reps >= low and s.weight < weight]
        if within:
            usual = max(within)
            if weight - usual <= facts.step:
                return None
            return _OffRange(
                max(heavy, key=lambda s: s.reps),
                tuple(s for s in counted_sets(session) if s.weight == usual),
            )
    return None


def _as_last(facts: Facts, sets: tuple[SetFact, ...]) -> Facts:
    """The facts as if the latest workout had consisted of these sets."""
    last = Session(facts.history[-1].day, sets)
    return replace(facts, history=(*facts.history[:-1], last))


def _by_strength(off: _OffRange, facts: Facts, config: EngineConfig) -> Decimal:
    target = facts.target
    weight = bold_weight([off.heavy], _middle(target), 0, config.bold_cap, facts.step)
    held = SetFact(Kind.WORK, weight, target.reps_low)
    # A break takes the same share off this weight; it never adds to it.
    return min(weight, apply_break(Draft(weight), _as_last(facts, (held,)), config).weight)


def _skip_light_day(facts: Facts, config: EngineConfig) -> Facts:
    """One workout far lighter than the normal one before it does not move the weight.

    The sets of the normal workout take its place, under its date. Not when the user was
    careful for a reason: pain, sickness or an injury.
    """
    if len(facts.history) < 2 or facts.pain or facts.break_reason in _UNWELL:
        return facts
    before, last = facts.history[-2:]
    scheme, low, high = facts.target.scheme, facts.target.reps_low, facts.target.reps_high
    weight = working_weight(last, scheme, low, high)
    if (
        weight <= 0
        or weight > working_weight(before, scheme, low, high) * config.light_day_share
        or missed(before, facts)
        or any(before.day < day <= facts.today for day in facts.unwell_days)
        or (last.day - before.day).days > config.familiar_days
        or rest_of_muscles(facts.muscle_days, before.day, facts.today) >= config.breaks[0].days
    ):
        return facts
    normal = Session(last.day, before.sets, before.imported)
    return replace(facts, history=(*facts.history[:-2], normal))


@dataclass(frozen=True)
class _Proven:
    """A weight heavier than the latest one that was worked with in full sets."""

    sets: tuple[SetFact, ...]  # of the workout that proved it, with that weight
    weight: Decimal
    lately: bool  # among the latest workouts, with no pause after it
    day: date  # of the workout that proved it
    current: Decimal  # the working weight of the latest workout, lighter than `weight`


def _find_proven(facts: Facts, config: EngineConfig) -> _Proven | None:
    target = facts.target
    careful = facts.pain or facts.break_reason in _UNWELL
    if target.scheme != Scheme.STRAIGHT or careful or len(facts.history) < 2:
        return None
    low, high = target.reps_low, target.reps_high
    current = working_weight(facts.history[-1], target.scheme, low, high)
    recent = facts.history[-config.proven_lookback :]
    found: tuple[Decimal, int] | None = None
    for index, session in enumerate(recent):
        within = [s.weight for s in counted_sets(session) if s.reps >= low]
        full = [w for w in within if w > current and within.count(w) >= config.proven_sets]
        if full and (found is None or max(full) >= found[0]):
            found = (max(full), index)
    if current <= 0 or found is None:
        return None
    # Two lighter workouts running are a step down taken on purpose: follow the user.
    if all(working_weight(x, target.scheme, low, high) < found[0] for x in recent[-2:]):
        return None
    weight, index = found
    # Falling short with it since then takes the proof back.
    for session in reversed(recent[index + 1 :]):
        tried = [s for s in counted_sets(session) if s.weight >= weight]
        if tried:
            if all(s.reps < low for s in tried):
                return None
            break
    days = sorted(
        {s.day for s in recent[index:]}
        | {day for day in facts.light_days if day > recent[index].day}
        | {facts.today}
    )
    lately = len(recent) - index <= config.proven_workouts and all(
        (b - a).days <= config.proven_gap_days for a, b in pairwise(days)
    )
    sets = tuple(s for s in counted_sets(recent[index]) if s.weight == weight)
    return _Proven(sets, weight, lately, recent[index].day, current)


def suggest(facts: Facts, config: EngineConfig) -> Suggestion:
    target = facts.target
    history = tuple(s for s in facts.history if counted_sets(s))
    if not history:
        light = facts.light_start
        code = Code.FIRST_TIME if light is None else Code.FIRST_TIME_LIGHT
        return Suggestion(
            weight=light,
            reps_low=target.reps_low,
            reps_high=target.reps_high,
            sets=target.sets,
            scheme=target.scheme,
            lead_ins=(),
            reasons=(Reason(Rule.FIRST_TIME, code, light),),
            flags=(Flag.LOW_DATA,),
            main=code,
        )

    facts = _skip_light_day(replace(facts, history=history), config)
    off = _find_off_range(facts)
    proven = None if off is not None else _find_proven(facts, config)
    judged = facts if off is None else _as_last(facts, off.usual)
    if proven is not None and proven.lately:
        judged = _as_last(facts, proven.sets)
    draft = Draft(
        weight=working_weight(judged.history[-1], target.scheme, target.reps_low, target.reps_high)
    )
    for rule in BASE:
        draft = rule(draft, judged, config)
    draft, reps_high, options = _choose(draft, judged, config)
    if proven is not None:
        held = draft.reasons[-1].code in (Code.ADD_REPS, Code.SETS_SHORT)
        if proven.lately and held:
            draft = draft.explain(
                Rule.DOUBLE_PROGRESSION,
                Code.PROVEN,
                draft.weight,
                usual=proven.weight,
                last=proven.current,
                day=proven.day.isoformat(),
            )
        elif not proven.lately and held:
            draft = draft.explain(
                Rule.DOUBLE_PROGRESSION, Code.SECURE_FIRST, draft.weight, usual=proven.weight
            )
    if off is not None:
        draft = draft.explain(
            Rule.FAILURE,
            Code.OFF_RANGE,
            draft.weight,
            heavy=off.heavy.weight,
            reps=off.heavy.reps,
            usual=off.usual[0].weight,
        )

    base = draft
    main = base_main = base.reasons[-1].code
    for rule in LIMITS:
        after = rule(draft, judged, config)
        added = [r for r in after.reasons[len(draft.reasons) :] if r.code != Code.INJURY_WARNING]
        if added and (after.weight != draft.weight or added[-1].code in _ALWAYS_SAID):
            main = added[-1].code
        draft = after

    limit, due = None, None
    if main != base_main:
        # A limit took over: the choices progression offered are gone.
        options, reps_high = (), target.reps_high
        if main not in _NOT_HOLDS:
            limit, due = main, base.weight
    else:
        if draft.flags:
            options, reps_high = (), target.reps_high
        if main == Code.LIMIT_REACHED:
            limit, due = main, base.due

    if off is not None:
        # Already reduced for a break, so a limit does not take the choice away.
        strength = _by_strength(off, facts, config)
        careful = main in _CAUTIONS or Flag.INJURY in draft.flags
        offered = strength > draft.weight and not careful
        options = (Option(Choice.STRENGTH, strength),) if offered else ()

    if facts.light_week:
        usual = base.weight
        if any(r.code in _ADDED for r in base.reasons):
            usual = min(
                usual,
                working_weight(
                    judged.history[-1], target.scheme, target.reps_low, target.reps_high
                ),
            )
        draft, main = apply_light_week(draft, usual, facts, config), Code.LIGHT_WEEK
        options, reps_high, limit, due = (), target.reps_high, None, None

    targets = None
    if draft.weight is not None and not facts.light_week:
        phase = (
            target.progression == Progression.REPS
            and is_big_step(
                facts.step, draft.weight + body_under(facts.weight_type, facts.body), config
            )
            and not is_familiar(draft.weight + facts.step, facts, config)
        )
        targets = set_targets(facts, draft.weight, main, draft.flags, phase, config)
    if (
        targets is not None
        and targets.mode == TargetMode.GROW
        and (targets.near_top or targets.stale >= config.stuck_workouts)
        and main in (Code.ADD_REPS, Code.MORE_REPS)
        and limit is None
        and not any(option.choice == Choice.WEIGHT for option in options)
    ):
        options = (*options, Option(Choice.STUCK, draft.weight + facts.step, target.reps_high))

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
        reps_high=reps_high,
        sets=target.sets,
        scheme=target.scheme,
        lead_ins=lead_ins,
        reasons=draft.reasons,
        flags=draft.flags,
        options=options,
        main=main,
        would_be=due if due is not None and due > draft.weight else None,
        limit=limit,
        targets=targets,
    )


def _sharp_drop(done: SetFact, first: SetFact, rested: int, config: EngineConfig) -> Reason | None:
    """Far fewer repetitions than the first set at this weight managed."""
    if done.weight != first.weight:
        return None
    short = rested < config.drop_rest_seconds
    share = config.drop_share if short else config.severe_drop_share
    if done.reps > first.reps * share:
        return None
    params = {"first": str(first.reps), "reps": str(done.reps)}
    if short:
        params["extra"] = str(config.rest_more_seconds)
    code = Code.REST_MORE if short else Code.ENOUGH_FOR_TODAY
    return Reason(Rule.ADJUST, code, done.weight, params)


def _lighter(weight: Decimal, step: Decimal, steps: int, weight_type: WeightType) -> Decimal | None:
    """Some steps off, never below the floor; None where there is nothing to take."""
    if weight_type == WeightType.ASSISTED:
        return None
    floor = Decimal(0) if weight_type == WeightType.ADDED else step
    lighter = max(weight - step * steps, floor)
    return lighter if lighter < weight else None


def _weight_for_range(
    done: SetFact,
    target: Target,
    step: Decimal,
    config: EngineConfig,
    floor: Decimal | None,
    body: Decimal = Decimal(0),
) -> Decimal | None:
    """The weight with which the bottom of the range is reachable, by Epley; None if unknown.

    With `body` the load is the body and the weight together; help has no floor.
    """
    maximum = estimate_max(replace(done, weight=done.weight + body), config)
    if maximum is None:
        return None
    reachable = maximum / (1 + Decimal(target.reps_low) / 30)
    reachable = max(reachable, (done.weight + body) * (1 - config.far_miss_max_drop))
    weight = round_to_step(reachable - body, step)
    return weight if floor is None else max(weight, floor)


def adjust_during_workout(
    done: SetFact,
    target: Target,
    step: Decimal,
    config: EngineConfig,
    *,
    weight_type: WeightType = WeightType.TOTAL,
    first: SetFact | None = None,
    rested: int | None = None,
    last_set: bool = False,
    record: bool = False,
    planned_weight: Decimal | None = None,
    new_weight_from: Decimal | None = None,
    body_weight: Decimal | None = None,
) -> Reason | None:
    """The failure rule applied to a single set.

    new_weight_from is the former working weight when the suggestion has just added to it:
    the new weight gets two workouts to get used to, a few reps under the range included.

    first is the first working set when done is a later one, rested the seconds before it.
    TOO_HEAVY means the next sets get the new weight; the rest is only a proposal.
    After the last set nothing is left to lower: a set to failure that still reached the bottom
    of the range is a good result, only one that fell short is too heavy.
    """
    body = body_under(weight_type, body_weight)
    getting_used = (
        new_weight_from is not None
        and planned_weight is not None
        and done.weight == planned_weight
        and weight_type != WeightType.ASSISTED
    )
    if getting_used:
        slack = target.reps_low - config.new_weight_slack_reps
        nothing_left = reserve_of(done) == 0 and done.reps <= target.reps_low + 1
        if done.reps >= target.reps_low and nothing_left:
            return None  # the bottom of the range on a new weight is the goal reached
        if slack <= done.reps < target.reps_low:
            params = {"low": str(target.reps_low), "slack": str(slack)}
            return Reason(Rule.ADJUST, Code.NEW_WEIGHT_OK, done.weight, params)
        if done.reps < slack and not last_set:
            # Back to the weight that was done for the whole range; the new one is tried again
            # next time all the same.
            params = {
                "low": str(target.reps_low),
                "high": str(target.reps_high),
                "back": "1",
                "new": str(planned_weight),
            }
            return Reason(Rule.ADJUST, Code.TOO_HEAVY, new_weight_from, params)
    # After the last set no rest is left to lengthen and no weight to choose.
    if first is not None and rested is not None and not last_set:
        dropped = _sharp_drop(done, first, rested, config)
        if dropped is not None:
            # A few repetitions are more than tiredness: lighter weights are offered with the
            # rest, never set on their own.
            if done.reps <= config.lighter_offer_reps and done.reps < target.reps_low:
                params = dict(dropped.params)
                one = _lighter(done.weight, step, 1, weight_type)
                two = _lighter(done.weight, step, 2, weight_type)
                if one is not None:
                    params["lighter"] = str(one)
                if two is not None and two != one and done.reps < config.very_low_reps:
                    params["lighter2"] = str(two)
                return replace(dropped, params=params)
            return dropped
    reserve = reserve_of(done)
    missed = done.reps < target.reps_low
    # Nothing left near the bottom: the next set would fall short.
    gave_out = not last_set and reserve == 0 and done.reps <= target.reps_low + 1
    dropped_in_range = (
        gave_out
        and not missed
        and first is not None
        and first.weight == done.weight
        and first.reps - done.reps >= config.choice_drop_reps
    )
    if dropped_in_range:
        # Still in the range, but fewer reps than the first set: tiredness as much as weight.
        # The user chooses: a longer rest, a lighter weight, or the same one.
        assert first is not None
        # Another minute is always offered: even after a long rest the fall may be tiredness
        # that a minute more takes away, and the user decides.
        params = {"first": str(first.reps), "reps": str(done.reps)}
        params["extra"] = str(config.rest_more_seconds)
        one = _lighter(done.weight, step, 1, weight_type)
        if one is not None:
            params["lighter"] = str(one)
        return Reason(Rule.ADJUST, Code.REST_MORE, done.weight, params)
    if missed or gave_out:
        params = {"low": str(target.reps_low), "high": str(target.reps_high)}
        lighter = done.weight - step
        helped = weight_type == WeightType.ASSISTED or done.weight < 0
        # Help can always grow; a weight stops at its floor.
        floor = None if helped else Decimal(0) if weight_type == WeightType.ADDED else step
        if floor is not None:
            if done.weight <= floor:
                return Reason(Rule.BOUNDS, Code.AT_FLOOR, done.weight, params)
            lighter = max(lighter, floor)
        if missed and done.reps == target.reps_low - config.two_steps_miss_reps:
            two = done.weight - 2 * step
            lighter = min(lighter, two if floor is None else max(two, floor))
        load = done.weight + body
        far_miss = missed and done.reps <= target.reps_low - config.far_miss_reps and load > 0
        if far_miss:
            # Far under the range: a step is not enough, so the weight is worked out.
            worked = _weight_for_range(done, target, step, config, floor, body)
            if worked is not None:
                lighter = min(lighter, worked)
        if planned_weight is not None and planned_weight < done.weight:
            if far_miss:
                # A single far above the plan says how strong the user is, not what they can
                # do for the range: the working level stays where the plan has it.
                lighter = planned_weight
            elif missed and planned_weight < lighter:
                # Heavier than the plan and short of the range: halfway back to the plan.
                half = (planned_weight + lighter) / 2
                lighter = (half / step).quantize(Decimal(1), ROUND_FLOOR) * step
            # The plan is as far down as the next sets go.
            lighter = max(lighter, planned_weight)
        if record:
            params["record"] = "1"
        if last_set:
            params["last"] = "1"  # said as advice for an extra set only
        return Reason(Rule.ADJUST, Code.TOO_HEAVY, lighter, params)
    # After the last set there is no set to take a heavier weight for.
    if last_set:
        return None
    if weight_type == WeightType.ASSISTED and done.weight + step > 0:
        return None
    # The nearer to the bottom of the range, the more has to be left in reserve.
    easy = reserve is not None and (
        (done.reps >= target.reps_high and reserve >= config.easy_reps_in_reserve)
        or (done.reps >= _middle(target) and reserve >= config.very_easy_reps_in_reserve)
    )
    far = done.reps >= target.reps_high + config.far_above_reps
    load = done.weight + body
    if far and load > 0 and not is_big_step(step, load, config):
        # Far above the range: the weight is clearly light, a jump by strength is offered.
        jump = bold_weight(
            [done], _middle(target), config.bold_reserve, config.far_above_cap, step, body
        )
        jump = max(jump, done.weight + 2 * step)
        if weight_type == WeightType.ASSISTED:
            jump = min(jump, Decimal(0))  # no help at all is as far as help goes
        if jump > done.weight + step:
            params = {"step": str(jump - done.weight), "careful": str(jump - step)}
            return Reason(Rule.ADJUST, Code.OFFER_MORE, jump, params)
    if easy or done.reps >= target.reps_high + config.offer_extra_reps:
        params = {"step": str(step)}
        if is_big_step(step, done.weight, config):
            params["big"] = "1"
        elif done.weight > 0:
            bold = bold_weight([done], _middle(target), config.bold_reserve, config.bold_cap, step)
            if bold > done.weight + step:
                params["bold"] = str(bold)
        return Reason(Rule.ADJUST, Code.OFFER_MORE, done.weight + step, params)
    return None


def ease_during_light_week(done: SetFact, adjustment: Reason | None) -> Reason | None:
    """Only what makes the next sets easier is said in a light week."""
    if adjustment is not None and adjustment.code in (
        Code.TOO_HEAVY,
        Code.AT_FLOOR,
        Code.ENOUGH_FOR_TODAY,
    ):
        return adjustment
    if reserve_of(done) == 0:
        return Reason(Rule.LIGHT_WEEK, Code.KEEP_RESERVE, done.weight)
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
