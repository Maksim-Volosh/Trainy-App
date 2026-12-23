"""The rules of a suggestion. Each looks at the facts and either leaves the draft alone or
changes the weight and says why. The base ones say what progression gives; the limits come
after them and say what keeps the weight from it."""

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import ROUND_FLOOR, Decimal
from itertools import pairwise
from statistics import median

from app.engine.config import EngineConfig
from app.engine.records import estimate_max
from app.engine.sets import (
    counted_sets,
    judged_sets,
    reserve_of,
    round_up_to_step,
    working_weight,
)
from app.engine.types import (
    BreakReason,
    Code,
    Facts,
    Flag,
    Kind,
    PastExercise,
    PersonalBreak,
    Progression,
    Reason,
    Rule,
    Scheme,
    Session,
    SetFact,
    WeightType,
)


@dataclass(frozen=True)
class Draft:
    weight: Decimal
    reasons: tuple[Reason, ...] = ()
    flags: tuple[Flag, ...] = ()
    # The weight that was due before the reserve rule held it.
    due: Decimal | None = None

    def explain(self, rule: Rule, code: Code, weight: Decimal, **params: object) -> Draft:
        reason = Reason(rule, code, weight, {key: str(value) for key, value in params.items()})
        return replace(self, weight=weight, reasons=(*self.reasons, reason))


def planned_sets(session: Session, facts: Facts) -> list[SetFact]:
    """The sets at the working weight the plan asked for, in the order done.

    Sets past the plan are extra work: they may set records, but a tired one does not count
    as a miss. A pyramid is judged by its heavy sets as before.
    """
    target = facts.target
    sets = judged_sets(session, target.scheme, target.reps_low, target.reps_high)
    if target.scheme == Scheme.PYRAMID or target.sets <= 0:
        return sets
    return sets[: target.sets]


def missed(session: Session, facts: Facts) -> bool:
    return any(s.reps < facts.target.reps_low for s in planned_sets(session, facts))


def is_big_step(step: Decimal, weight: Decimal, config: EngineConfig) -> bool:
    return step > abs(weight) * config.big_step


def body_under(weight_type: WeightType, body: Decimal | None) -> Decimal:
    """The body under the weight, where the weight is on top of it or help; known or not."""
    if body is None or weight_type not in (WeightType.ADDED, WeightType.ASSISTED):
        return Decimal(0)
    return body


def nearly_topped(session: Session, facts: Facts, missing: int, config: EngineConfig) -> bool:
    """Every planned set done, none more than one short of the top and at most `missing` in all.

    Only with even targets, where the last repetitions at the top are not waited for. A big
    step is another matter: there the repetitions grow first.
    """
    target = facts.target
    if (
        not facts.even_targets
        or target.scheme != Scheme.STRAIGHT
        or target.progression != Progression.REPS
        or missing <= 0
    ):
        return False
    sets = planned_sets(session, facts)
    if len(sets) < target.sets or is_big_step(
        facts.step, sets[0].weight + body_under(facts.weight_type, facts.body), config
    ):
        return False
    least = max(target.reps_low, target.reps_high - 1)
    short = sum(max(target.reps_high - s.reps, 0) for s in sets)
    return min(s.reps for s in sets) >= least and short <= missing


def _missing(facts: Facts, config: EngineConfig) -> int:
    return config.raise_missing if facts.target.sets >= config.raise_missing_sets else 0


def earned_early(session: Session, facts: Facts, config: EngineConfig) -> bool:
    """The weight goes up before the last repetition at the top."""
    return nearly_topped(session, facts, _missing(facts, config), config)


def earned_by_choice(session: Session, facts: Facts, config: EngineConfig) -> bool:
    """One repetition further from it the next weight is offered with a button."""
    return nearly_topped(session, facts, _missing(facts, config) + 1, config)


def _sets_short(draft: Draft, facts: Facts, config: EngineConfig, top: int) -> Draft:
    """Fewer sets than planned, all of them good: the weight waits for the rest.

    The same smaller number several workouts running is the user's own choice: `fewer`
    asks whether the plan should have that many.
    """
    done = len(planned_sets(facts.history[-1], facts))
    params: dict[str, object] = {"top": top, "done": done, "sets": facts.target.sets}
    recent = facts.history[-config.fewer_sets_workouts :]
    if len(recent) == config.fewer_sets_workouts and all(
        len(sets := planned_sets(session, facts)) == done and all(s.reps >= top for s in sets)
        for session in recent
    ):
        params["fewer"] = done
    return draft.explain(Rule.DOUBLE_PROGRESSION, Code.SETS_SHORT, draft.weight, **params)


def apply_double_progression(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    last = facts.history[-1]
    sets = planned_sets(last, facts)
    if facts.target.progression == Progression.EVERY:
        if missed(last, facts):
            return draft  # the failure rule explains what happens next
        if facts.target.scheme != Scheme.PYRAMID and len(sets) < facts.target.sets:
            return _sets_short(draft, facts, config, facts.target.reps_low)
        return draft.explain(
            Rule.DOUBLE_PROGRESSION, Code.ALL_DONE, draft.weight + facts.step, step=facts.step
        )
    high = facts.target.reps_high
    # Every planned set has to reach the top; a pyramid has one heavy set by design. Fewer
    # will do when they are clearly above it and the exercise was not left for long.
    light = (
        len(sets) >= config.proven_sets
        and all(s.reps >= high + config.offer_extra_reps for s in sets)
        and (facts.today - facts.last_done).days <= config.proven_gap_days
    )
    enough = facts.target.scheme == Scheme.PYRAMID or len(sets) >= facts.target.sets or light
    if enough and all(s.reps >= high for s in sets):
        return draft.explain(
            Rule.DOUBLE_PROGRESSION,
            Code.TOP_REACHED,
            draft.weight + facts.step,
            top=high,
            step=facts.step,
        )
    if earned_early(last, facts, config):
        return draft.explain(
            Rule.DOUBLE_PROGRESSION,
            Code.TOP_REACHED,
            draft.weight + facts.step,
            top=high,
            step=facts.step,
            near=1,
        )
    if all(s.reps >= high for s in sets):
        return _sets_short(draft, facts, config, high)
    # The weight was reached only after a set to failure with a heavier one: told as it was.
    heavier = [
        s.weight
        for s in counted_sets(last)
        if s.kind == Kind.FAILURE and sets and s.weight > sets[0].weight
    ]
    if heavier:
        return draft.explain(
            Rule.DOUBLE_PROGRESSION,
            Code.ADD_REPS,
            draft.weight,
            top=high,
            done=max(s.reps for s in sets),
            after=max(heavier),
        )
    return draft.explain(Rule.DOUBLE_PROGRESSION, Code.ADD_REPS, draft.weight, top=high)


def _at_the_limit(session: Session, facts: Facts, config: EngineConfig) -> bool:
    """Every set done with nothing left, and not past the top of the range."""
    target = facts.target
    sets = judged_sets(session, target.scheme, target.reps_low, target.reps_high)
    enough = target.reps_high if target.progression == Progression.REPS else target.reps_low
    return (
        all(reserve_of(s) == 0 for s in sets)
        and (all(s.reps >= enough for s in sets) or earned_early(session, facts, config))
        and not all(s.reps > target.reps_high for s in sets)
    )


def apply_reserve(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    if not facts.addons.reserve:
        return draft
    target = facts.target
    last = facts.history[-1]
    sets = judged_sets(last, target.scheme, target.reps_low, target.reps_high)
    # Not every set has to be marked, but the last one has to be.
    if reserve_of(sets[-1]) is None:
        return draft
    last_weight = working_weight(last, target.scheme, target.reps_low, target.reps_high)
    if _at_the_limit(last, facts, config):
        previous = facts.history[-2] if len(facts.history) > 1 else None
        # The limit holds a weight once.
        if (
            previous is not None
            and working_weight(previous, target.scheme, target.reps_low, target.reps_high)
            == last_weight
            and _at_the_limit(previous, facts, config)
        ):
            return draft
        held = replace(draft, due=draft.weight)
        return held.explain(Rule.RESERVE, Code.LIMIT_REACHED, last_weight)
    reserves = [value for s in sets if (value := reserve_of(s)) is not None]
    middle = (target.reps_low + target.reps_high) / 2
    easy = all(v >= config.easy_reps_in_reserve for v in reserves)
    if easy and all(s.reps >= middle for s in sets) and draft.weight == last_weight:
        return draft.explain(Rule.RESERVE, Code.TOO_EASY, last_weight + facts.step, step=facts.step)
    return draft


def _heaviest(session: Session) -> Decimal | None:
    return max((s.weight for s in counted_sets(session)), default=None)


def _reached_top(session: Session, facts: Facts) -> bool:
    """Every planned set done and at the top: what makes the suggestion add weight."""
    sets = planned_sets(session, facts)
    if len(sets) < facts.target.sets or missed(session, facts):
        return False
    return facts.target.progression == Progression.EVERY or all(
        s.reps >= facts.target.reps_high for s in sets
    )


def set_total(session: Session, facts: Facts, ceiling: int) -> tuple[int, int]:
    """The repetitions of the planned sets, none counted past the ceiling, and their number."""
    sets = planned_sets(session, facts)
    return sum(min(s.reps, ceiling) for s in sets), len(sets)


def stuck_streak(
    history: tuple[Session, ...], facts: Facts, weight: Decimal, ceiling: int, config: EngineConfig
) -> int:
    """The latest full workouts at the weight that came close to the top with no new best.

    Excused workouts and those with fewer sets than planned are passed over.
    """
    target = facts.target
    totals: list[int] = []
    for session in history[-config.stuck_lookback :]:
        at = working_weight(session, target.scheme, target.reps_low, target.reps_high)
        total, done = set_total(session, facts, ceiling)
        if at == weight and done >= target.sets and session.day not in facts.excused_days:
            totals.append(total)
    near = target.sets * (ceiling - config.near_top_missing) + 1
    streak = 0
    for index in range(len(totals) - 1, 0, -1):
        if totals[index] < near or totals[index] > max(totals[:index]):
            break
        streak += 1
    return streak


def stalled_streak(
    history: tuple[Session, ...], facts: Facts, weight: Decimal, ceiling: int
) -> int:
    """The latest full workouts running at the weight with no new best, at any level.

    Another weight starts the count anew; excused and short workouts are passed over.
    """
    target = facts.target
    best, streak = 0, 0
    for session in history:
        if working_weight(session, target.scheme, target.reps_low, target.reps_high) != weight:
            best, streak = 0, 0
            continue
        total, done = set_total(session, facts, ceiling)
        if done < target.sets or session.day in facts.excused_days:
            continue
        if total > best:
            best, streak = total, 0
        else:
            streak += 1
    return streak


def new_weight(facts: Facts, config: EngineConfig) -> tuple[Decimal, Decimal, int] | None:
    """The weight the latest workouts try after the suggestion added it, the former one and
    how many workouts tried it; None when the weight is not new.

    The heaviest set counts, not the working weight: lowered after a hard set, a workout still
    tried the new weight.
    """
    if facts.target.scheme == Scheme.PYRAMID:
        return None
    history = facts.history
    weight = _heaviest(history[-1])
    if weight is None or weight <= 0:
        return None
    count = 0
    for session in reversed(history):
        if _heaviest(session) != weight:
            break
        count += 1
    if count == len(history):
        return None
    before = history[-count - 1]
    target = facts.target
    former = working_weight(before, target.scheme, target.reps_low, target.reps_high)
    added = Decimal(0) < weight - former <= 2 * facts.step
    if not added:
        return None
    # Added by the rules after the top, or taken with the button offered near it.
    chosen = facts.even_targets and (
        earned_by_choice(before, facts, config)
        or stuck_streak(history[:-count], facts, former, target.reps_high, config)
        >= config.stuck_workouts
    )
    if not _reached_top(before, facts) and not chosen:
        return None
    return weight, former, count


def _apply_new_weight(draft: Draft, facts: Facts, config: EngineConfig) -> Draft | None:
    """Two workouts to get used to a weight just added (owner's rule, 2026-12-18)."""
    new = new_weight(facts, config)
    if new is None:
        return None
    weight, former, count = new
    low, wanted = facts.target.reps_low, facts.target.sets
    last = facts.history[-1]
    tried = [s for s in counted_sets(last) if s.weight == weight][:wanted]
    if len(tried) >= wanted and all(s.reps >= low for s in tried):
        return None  # got used to it: the usual progression goes on
    if count == 1:
        return draft.explain(Rule.FAILURE, Code.NEW_WEIGHT_AGAIN, weight, low=low, former=former)
    before = [s for s in counted_sets(facts.history[-2]) if s.weight == weight][:wanted]
    if sum(s.reps for s in tried) > sum(s.reps for s in before):
        return draft.explain(Rule.FAILURE, Code.MISSED_GROWING, weight, low=low, former=former)
    return draft.explain(Rule.FAILURE, Code.NEW_WEIGHT_BACK, former, low=low, new=weight)


def _other_range(facts: Facts, config: EngineConfig) -> tuple[Decimal, int, int] | None:
    """The same repetitions far under the range workouts running, the weight held or grown:
    the user trains another way (5 x 5) on purpose. Returns (weight, reps, sets)."""
    target = facts.target
    recent = facts.history[-config.other_range_workouts :]
    if target.scheme == Scheme.PYRAMID or facts.pain or len(recent) < config.other_range_workouts:
        return None
    weights: list[Decimal] = []
    reps: list[int] = []
    counts: list[int] = []
    for session in recent:
        sets = judged_sets(session, target.scheme, target.reps_low, target.reps_high)
        if not sets:
            return None
        weights.append(sets[0].weight)
        reps.extend(s.reps for s in sets)
        counts.append(len(sets))
    far = target.reps_low - max(reps) >= config.two_steps_miss_reps
    same = max(reps) - min(reps) <= 1 and len(set(counts)) == 1
    if not far or not same or weights != sorted(weights) or weights[-1] <= 0:
        return None
    return weights[-1], min(reps), counts[-1]


def apply_failure(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    adapting = _apply_new_weight(draft, facts, config)
    if adapting is not None:
        return adapting
    last = facts.history[-1]
    if not missed(last, facts):
        return draft
    other = None if facts.range_kept else _other_range(facts, config)
    if other is not None:
        return draft.explain(Rule.FAILURE, Code.OTHER_RANGE, other[0], reps=other[1], sets=other[2])
    scheme = facts.target.scheme
    weight = working_weight(last, scheme, facts.target.reps_low, facts.target.reps_high)
    low = facts.target.reps_low
    previous = facts.history[-2] if len(facts.history) > 1 else None
    twice = (
        previous is not None
        and working_weight(previous, scheme, facts.target.reps_low, facts.target.reps_high)
        == weight
        and missed(previous, facts)
    )
    # The typical set, not the worst one: one tired set says less than the rest of them.
    typical = int(median(s.reps for s in planned_sets(last, facts)))
    far = low - typical >= config.two_steps_miss_reps
    lighter = [
        w
        for s in reversed(facts.history)
        if (w := working_weight(s, scheme, facts.target.reps_low, facts.target.reps_high)) < weight
    ]
    if far:
        # Far under the range: the same weight again would fail again, two steps down at once.
        back = weight - 2 * facts.step
        if twice and lighter:
            back = min(back, lighter[0])
        if facts.range_kept and weight > 0:
            # The user wants the range after a style of their own: the weight for it at once.
            best = max(s.weight * (1 + Decimal(s.reps) / 30) for s in planned_sets(last, facts))
            reachable = best / (1 + Decimal(low) / 30)
            fit = (reachable / facts.step).quantize(Decimal(1), ROUND_FLOOR) * facts.step
            back = max(min(back, fit), facts.step)
        return draft.explain(Rule.FAILURE, Code.MISSED_FAR, back, low=low, reps=typical)
    if not twice:
        # The numbers of the miss, and of the last good workout at this weight if there was one.
        said: dict[str, object] = {
            "low": low,
            "reps": min(s.reps for s in planned_sets(last, facts)),
        }
        for earlier in reversed(facts.history[:-1]):
            if working_weight(
                earlier, scheme, facts.target.reps_low, facts.target.reps_high
            ) == weight and not missed(earlier, facts):
                said["best"] = max(s.reps for s in planned_sets(earlier, facts))
                said["day"] = earlier.day.isoformat()
                break
        return draft.explain(Rule.FAILURE, Code.MISSED_ONCE, weight, **said)
    back = lighter[0] if lighter else weight - facts.step
    return draft.explain(Rule.FAILURE, Code.MISSED_TWICE, back, low=low)


def rest_of_muscles(muscle_days: tuple[date, ...], start: date, end: date) -> int:
    """The longest time the muscles went without load between two days.

    Doing other exercises for the same muscles is not a break from it.
    """
    days = [start, *(day for day in muscle_days if start < day < end), end]
    return max((later - earlier).days for earlier, later in pairwise(days))


def _recent_rest(facts: Facts, config: EngineConfig) -> int:
    """The longest time without load since the exercise was done, of those still felt.

    A pause that ended long ago has been worked off by the training since.
    """
    start, today = facts.history[-1].day, facts.today
    days = [start, *(day for day in facts.muscle_days if start < day < today), today]
    since = today - timedelta(days=config.familiar_days)
    return max((later - earlier).days for earlier, later in pairwise(days) if later >= since)


def _best_estimate(session: Session, config: EngineConfig) -> Decimal | None:
    estimates = (estimate_max(fact, config) for fact in counted_sets(session))
    return max((e for e in estimates if e is not None), default=None)


def personal_break_share(
    past: Iterable[PastExercise], unwell_days: tuple[date, ...], config: EngineConfig
) -> PersonalBreak | None:
    """The median loss over every return to an exercise after a pause for rest.

    Compares the best estimated maximum of the workout after the pause with the one of the
    workout before it: the user may have taken another weight for other repetitions.
    """
    ratios = []
    for exercise in past:
        for before, after in pairwise(exercise.sessions):
            rest = rest_of_muscles(exercise.muscle_days, before.day, after.day)
            if rest < config.breaks[0].days:
                continue
            # A pause the user explained by sickness or an injury says nothing about rest.
            if any(before.day < day <= after.day for day in unwell_days):
                continue
            old, new = _best_estimate(before, config), _best_estimate(after, config)
            if old is not None and new is not None:
                ratios.append(new / old)
    if len(ratios) < config.personal_returns:
        return None
    loss = max(Decimal(0), 1 - median(ratios)).quantize(Decimal("0.001"))
    return PersonalBreak(loss, len(ratios))


def _find_break(facts: Facts, config: EngineConfig) -> int | None:
    """Index of the first workout after the latest break."""
    history = facts.history
    for index in range(len(history) - 1, 0, -1):
        rest = rest_of_muscles(facts.muscle_days, history[index - 1].day, history[index].day)
        if rest >= config.breaks[0].days:
            return index
    return None


def _weight_in_range(history: tuple[Session, ...], facts: Facts) -> Decimal | None:
    """The latest working weight every set of which stayed within the range."""
    for session in reversed(history):
        if not missed(session, facts):
            return working_weight(
                session, facts.target.scheme, facts.target.reps_low, facts.target.reps_high
            )
    return None


def _way_back(weight: Decimal, before: Decimal, step: Decimal) -> Decimal:
    """Half of what is left, at least a step."""
    return min(before, weight + max(step, round_up_to_step((before - weight) / 2, step)))


def _apply_return(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    """Back to the weight from before the break while every set gets done."""
    index = _find_break(facts, config)
    if index is None:
        return draft
    scheme = facts.target.scheme
    before = _weight_in_range(facts.history[:index], facts)
    since = facts.history[index:]
    if (
        before is None
        or len(since) > config.return_workouts
        or any(max(f.weight for f in counted_sets(s)) >= before or missed(s, facts) for s in since)
    ):
        return draft
    weight = working_weight(since[-1], scheme, facts.target.reps_low, facts.target.reps_high)
    back = _way_back(weight, before, facts.step)
    return draft.explain(Rule.BREAK, Code.RETURNING, back, before=before, step=back - weight)


def _warn_injury(draft: Draft) -> Draft:
    draft = replace(draft, flags=(*draft.flags, Flag.INJURY))
    return draft.explain(Rule.BREAK, Code.INJURY_WARNING, draft.weight)


def _hold_unwell(draft: Draft, facts: Facts, pause: int) -> Draft:
    """No adding after sickness or with an injury."""
    weight = min(
        draft.weight,
        working_weight(
            facts.history[-1], facts.target.scheme, facts.target.reps_low, facts.target.reps_high
        ),
    )
    if facts.break_reason == BreakReason.SICK:
        return draft.explain(Rule.BREAK, Code.SHORT_SICK, weight, days=pause)
    return _warn_injury(draft.explain(Rule.BREAK, Code.SHORT_INJURY, weight, days=pause))


def _reduced(weight: Decimal, percent: Decimal, step: Decimal) -> Decimal:
    # Subtracting the size of the weight also means more help for assisted exercises.
    return min(weight, round_up_to_step(weight - abs(weight) * percent / 100, step))


def apply_light_week(draft: Draft, usual: Decimal, facts: Facts, config: EngineConfig) -> Draft:
    """Less than the usual weight, by a step at least; a limit that goes lower stays."""
    weight = _reduced(usual, config.light_week_percent, facts.step)
    if weight == usual:
        weight = usual - facts.step
    if facts.weight_type != WeightType.ASSISTED and usual >= 0:
        floor = Decimal(0) if facts.weight_type == WeightType.ADDED else facts.step
        weight = max(weight, min(usual, max(floor, facts.light_floor or floor)))
    return draft.explain(Rule.LIGHT_WEEK, Code.LIGHT_WEEK, min(draft.weight, weight), usual=usual)


def _after_long_gap(draft: Draft, facts: Facts, config: EngineConfig, days: int) -> Draft:
    """Long since this exercise, though the muscles worked: the habit has faded a little.

    No more than the usual weight; after half a year a step under it, two when the sets
    with it were not far above the top of the range.
    """
    last = facts.history[-1]
    usual = working_weight(last, facts.target.scheme, facts.target.reps_low, facts.target.reps_high)
    step = facts.step
    code = Code.LONG_GAP_HOLD
    weight = usual
    if days >= config.gap_ease_days:
        code = Code.LONG_GAP_EASE
        weakest = min(s.reps for s in counted_sets(last) if s.weight == usual)
        steps = 1 if weakest >= facts.target.reps_high + config.offer_extra_reps else 2
        weight = usual - step * steps
        if facts.weight_type != WeightType.ASSISTED and usual > 0:
            floor = Decimal(0) if facts.weight_type == WeightType.ADDED else step
            weight = max(weight, floor)
    if draft.weight < weight:
        return draft  # another rule already goes lower
    last_weight = working_weight(
        last, facts.target.scheme, facts.target.reps_low, facts.target.reps_high
    )
    if weight < last_weight:
        draft = replace(draft, flags=(*draft.flags, Flag.AFTER_BREAK))
    return draft.explain(Rule.BREAK, code, weight, days=days, weeks=days // 7, usual=usual)


def apply_break(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    if not facts.addons.breaks:
        return draft
    last = facts.history[-1]
    last_weight = working_weight(
        last, facts.target.scheme, facts.target.reps_low, facts.target.reps_high
    )
    pause = _recent_rest(facts, config)
    reason = facts.break_reason
    level = max((b for b in config.breaks if pause >= b.days), key=lambda b: b.days, default=None)

    if level is None:
        if reason == BreakReason.INJURY or (
            reason == BreakReason.SICK and pause >= config.break_days
        ):
            return _hold_unwell(draft, facts, pause)
        exercise_days = (facts.today - facts.last_done).days
        if exercise_days >= config.gap_hold_days:
            return _after_long_gap(draft, facts, config, exercise_days)
        # The exercise was only rotated out: nothing to reduce, but no reason to add.
        if exercise_days >= config.exercise_break_days and pause < config.exercise_break_days:
            if draft.weight <= last_weight:
                return draft
            return draft.explain(Rule.BREAK, Code.ROTATION_HOLD, last_weight, days=exercise_days)
        return _apply_return(draft, facts, config)

    percent = {BreakReason.SICK: level.sick, BreakReason.INJURY: level.injury}.get(
        reason, level.rest
    )
    reduced = _reduced(last_weight, percent, facts.step)
    personal = facts.personal_break
    # The user's own pauses may only make the reduction smaller, and only after rest.
    if (
        personal is not None
        and pause < config.personal_max_days
        and reason in (BreakReason.REST, BreakReason.BUSY)
    ):
        own = _reduced(last_weight, min(percent, personal.loss * 100), facts.step)
        if own != reduced:
            if draft.weight < own:
                return draft  # another rule already goes lower
            if own < last_weight:
                draft = replace(draft, flags=(*draft.flags, Flag.AFTER_BREAK))
            return draft.explain(
                Rule.BREAK,
                Code.BREAK_REDUCE_PERSONAL,
                min(draft.weight, own),
                days=pause,
                times=personal.returns,
            )
    if reduced == last_weight:
        # The step is too coarse for the reduction.
        if reason in (BreakReason.SICK, BreakReason.INJURY):
            return _hold_unwell(draft, facts, pause)
        if draft.weight <= last_weight:
            return draft
        return draft.explain(Rule.BREAK, Code.BREAK_HOLD, last_weight, days=pause)

    params: dict[str, object] = {
        "days": pause,
        "percent": round((last_weight - reduced) * 100 / abs(last_weight)),
    }
    before = _weight_in_range(facts.history, facts)
    if before is not None and before > reduced:
        weight, workouts = reduced, 0
        while weight < before:
            weight, workouts = _way_back(weight, before, facts.step), workouts + 1
        params |= {"before": before, "n": workouts}
    draft = replace(draft, flags=(*draft.flags, Flag.AFTER_BREAK))
    draft = draft.explain(Rule.BREAK, Code.BREAK_REDUCE, min(draft.weight, reduced), **params)
    return _warn_injury(draft) if reason == BreakReason.INJURY else draft


def apply_pain(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    if not facts.pain:
        return draft
    target = facts.target
    weight = min(
        draft.weight,
        working_weight(facts.history[-1], target.scheme, target.reps_low, target.reps_high),
    )
    before = [s for s in facts.history if facts.pain_since and s.day < facts.pain_since]
    if before:
        usual = working_weight(before[-1], target.scheme, target.reps_low, target.reps_high)
        if 0 < usual < weight:
            # Heavier since it hurts: back to the weight worked with before the pain.
            return draft.explain(Rule.PAIN, Code.PAIN_HOLD, usual, before=usual)
    return draft.explain(Rule.PAIN, Code.PAIN_HOLD, weight)


def apply_readiness(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    last_weight = working_weight(
        facts.history[-1], facts.target.scheme, facts.target.reps_low, facts.target.reps_high
    )
    if not facts.readiness_low or draft.weight <= last_weight:
        return draft
    return draft.explain(Rule.READINESS, Code.READINESS_HOLD, last_weight)


def apply_bounds(draft: Draft, facts: Facts, config: EngineConfig) -> Draft:
    """The weight stays what its type can mean; a rule never moves it past what was done."""
    last_weight = working_weight(
        facts.history[-1], facts.target.scheme, facts.target.reps_low, facts.target.reps_high
    )
    if facts.weight_type == WeightType.ASSISTED:
        most = max(Decimal(0), last_weight)
        if draft.weight > most:
            return draft.explain(Rule.BOUNDS, Code.NO_HELP, most)
        return draft
    if last_weight < 0:
        return draft  # assistance, whatever the type says
    floor = Decimal(0) if facts.weight_type == WeightType.ADDED else facts.step
    least = min(floor, last_weight)
    if draft.weight < least:
        return draft.explain(Rule.BOUNDS, Code.AT_FLOOR, least)
    return draft


# The order is fixed: a new rule is added to a chain without touching the others.
BASE = (apply_double_progression, apply_reserve, apply_failure)
LIMITS = (apply_break, apply_pain, apply_readiness, apply_bounds)
