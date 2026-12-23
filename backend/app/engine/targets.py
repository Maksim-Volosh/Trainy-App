"""Even targets: the repetitions of every set, built from what was done of late.

The weight is chosen by the other rules; here only the repetitions asked for and what is
said about them (docs/progression_plan.md).
"""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.engine.config import EngineConfig
from app.engine.rules import planned_sets, rest_of_muscles, set_total, stalled_streak, stuck_streak
from app.engine.sets import counted, counted_sets, working_weight
from app.engine.types import (
    Choice,
    Code,
    ExerciseVerdict,
    Facts,
    Flag,
    Progression,
    Reason,
    Rule,
    Scheme,
    Session,
    SetFact,
    SetTargets,
    Suggestion,
    TargetMode,
    VerdictCode,
)

_CAREFUL = (Code.SHORT_SICK, Code.SHORT_INJURY, Code.PAIN_HOLD, Code.READINESS_HOLD)


@dataclass(frozen=True)
class _Done:
    day: date
    total: int  # with the missing sets, if any, taken as the last one done
    excused: bool
    sets: int
    reps: int  # of the sets really done
    mixed: bool = False  # sets with other weights too: a ladder, not fewer sets


def split(total: int, sets: int, low: int) -> tuple[int, ...]:
    """The sum as even as it goes, the extra repetitions on the first sets; never under low."""
    each, extra = divmod(total, sets)
    return tuple(max(low, each + (1 if index < extra else 0)) for index in range(sets))


def _weight_of(session: Session, facts: Facts) -> Decimal:
    target = facts.target
    return working_weight(session, target.scheme, target.reps_low, target.reps_high)


def _since_reset(facts: Facts, config: EngineConfig) -> tuple[Session, ...]:
    """The workouts after the latest pause of the muscles, sickness or the mark of pain."""
    history = facts.history
    pause = config.breaks[0].days
    if rest_of_muscles(facts.muscle_days, history[-1].day, facts.today) >= pause:
        return ()
    start = 0
    for index in range(len(history) - 1, 0, -1):
        if rest_of_muscles(facts.muscle_days, history[index - 1].day, history[index].day) >= pause:
            start = index
            break
    kept = history[start:]
    if facts.unwell_days:
        kept = tuple(s for s in kept if s.day >= facts.unwell_days[-1])
    if facts.pain and facts.pain_since:
        kept = tuple(s for s in kept if s.day >= facts.pain_since)
    return kept


def _window(facts: Facts, weight: Decimal, ceiling: int, config: EngineConfig) -> list[_Done]:
    """Up to three latest full workouts at the weight, oldest first; without any, as many of
    those with fewer sets: as few as the latest one had. Of ladders only the latest counts."""
    target = facts.target
    oldest = facts.today - timedelta(days=config.familiar_days)
    excused = {*facts.excused_days, *facts.unwell_days}
    full: dict[date, _Done] = {}
    short: dict[date, _Done] = {}
    for session in _since_reset(facts, config)[-config.target_lookback_workouts :]:
        if session.day < oldest or _weight_of(session, facts) != weight:
            continue
        total, done = set_total(session, facts, ceiling)
        if done >= target.sets:
            # Of two workouts on one day the better one stands for it.
            if session.day not in full or total >= full[session.day].total:
                full[session.day] = _Done(session.day, total, session.day in excused, done, total)
        elif done:
            last = min(planned_sets(session, facts)[-1].reps, ceiling)
            filled = total + last * (target.sets - done)
            if session.day not in short or filled >= short[session.day].total:
                mixed = len(counted_sets(session)) > done
                short[session.day] = _Done(
                    session.day, filled, session.day in excused, done, total, mixed
                )
    window = [full[day] for day in sorted(full)]
    if not window and short:
        ordered = [short[day] for day in sorted(short)]
        latest = ordered[-1]
        if latest.mixed:
            return [latest]
        window = [done for done in ordered if done.sets == latest.sets and not done.mixed]
    return window[-config.target_window :]


def _basis(window: list[_Done], gap: int) -> tuple[int, bool]:
    """The sum to build on, and whether two weak workouts brought it down."""
    totals = [done.total for done in window]

    def weak(index: int) -> bool:
        return not window[index].excused and totals[index] <= max(totals[:index]) - gap

    if len(window) == 3 and weak(1) and weak(2):
        return max(totals[1:]), True
    return max(totals), False


def set_targets(
    facts: Facts,
    weight: Decimal,
    main: Code,
    flags: tuple[Flag, ...],
    big_step_phase: bool,
    config: EngineConfig,
) -> SetTargets | None:
    """None where even targets have nothing to say and everything stays as it was."""
    target = facts.target
    if (
        not facts.even_targets
        or target.scheme != Scheme.STRAIGHT
        or target.progression != Progression.REPS
        or target.sets <= 0
        or main == Code.OTHER_RANGE
        or not any(counted_sets(s) for s in facts.history)
    ):
        return None
    ceiling = target.reps_high + (config.big_step_extra_reps if big_step_phase else 0)
    careful = facts.pain or Flag.INJURY in flags or facts.readiness_low or main in _CAREFUL
    window = _window(facts, weight, ceiling, config)
    if not window:
        return SetTargets(
            mode=TargetMode.CAREFUL if careful else TargetMode.NEW,
            reps=(target.reps_low,) * target.sets,
            ceiling=ceiling,
            goal=None,
            best=None,
            basis=(),
            lowered=False,
            filled=False,
            open_last=not careful,
            stale=0,
            stalled=0,
            short_sets=None,
            short_best=None,
        )
    best, lowered = _basis(window, max(config.weak_gap_min, target.sets))
    goal = best if careful else min(best + 1, target.sets * ceiling)
    since = _since_reset(facts, config)
    stalled = stalled_streak(since, facts, weight, ceiling)
    fewer = window[-1].sets < target.sets
    habit = fewer and not window[-1].mixed
    return SetTargets(
        mode=TargetMode.CAREFUL if careful else TargetMode.GROW,
        reps=split(goal, target.sets, target.reps_low),
        ceiling=ceiling,
        goal=goal,
        best=best,
        basis=tuple(done.day for done in window),
        lowered=lowered,
        filled=fewer,
        open_last=not careful,
        stale=stuck_streak(since, facts, weight, ceiling, config),
        stalled=0 if careful or stalled % config.stalled_workouts else stalled,
        short_sets=window[-1].sets if habit else None,
        short_best=max(done.reps for done in window[1 if lowered else 0 :]) if habit else None,
    )


def set_note(
    done: SetFact, index: int, targets: SetTargets, weight: Decimal | None
) -> Reason | None:
    """What is said after a set that is not the last one, when nothing graver is to be said.

    `index` is the number of the set, from 0.
    """
    if done.weight != weight or index >= len(targets.reps) - 1:
        return None
    wanted = targets.reps[index]
    params = {
        "reps": str(done.reps),
        "target": str(wanted),
        "next": str(targets.reps[index + 1]),
        "high": str(targets.ceiling),
    }
    if done.reps > targets.ceiling:
        return Reason(Rule.ADJUST, Code.ABOVE_CEILING, done.weight, params)
    if done.reps > wanted:
        return Reason(Rule.ADJUST, Code.AHEAD, done.weight, params)
    return None


def during(
    adjustment: Reason | None,
    done: SetFact,
    index: int,
    targets: SetTargets,
    weight: Decimal | None,
    known: bool,
    config: EngineConfig,
) -> Reason | None:
    """What is said after a set with even targets; `index` is the number of the set, from 0.

    On a known exercise a set that went easily brings no heavier weight before all are done,
    unless it went so far over the ceiling that the weight is plainly wrong.
    """
    if adjustment is None:
        return set_note(done, index, targets, weight)
    if (
        adjustment.code == Code.OFFER_MORE
        and known
        and done.reps < targets.ceiling + config.far_above_reps
    ):
        return Reason(Rule.ADJUST, Code.EASY_LATER, done.weight, {})
    if adjustment.code == Code.GOAL_KEPT and index + 1 < len(targets.reps):
        params = adjustment.params | {"goal_reps": str(targets.reps[index + 1])}
        return Reason(adjustment.rule, adjustment.code, adjustment.weight, params)
    return adjustment


def verdict(
    today: tuple[SetFact, ...],
    targets: SetTargets,
    weight: Decimal,
    low: int,
    high: int,
    later: Suggestion,
    config: EngineConfig,
    *,
    new_weight: bool,
    first_time_with_it: bool,
    pain: bool,
) -> ExerciseVerdict | None:
    """The last word on an exercise, agreeing with what will be said next time.

    `later` is the suggestion of the next workout, today's sets counted. None until every
    planned set is done with the weight, or when there is nothing to compare them with. Someone
    who keeps doing fewer sets is judged by those: the caller asks once the workout is over.
    """
    sets = len(targets.reps)
    done = counted(today)
    reps = [s.reps for s in done if s.weight == weight][:sets]
    short = len(reps) < sets and targets.short_sets == len(reps) == len(done)
    if later.weight is None or (len(reps) < sets and not short):
        return None
    params: dict[str, str] = {}
    if reps[-1] > targets.ceiling:
        params["over"] = str(reps[-1])
    params["high"] = str(targets.ceiling)
    next_reps = later.targets.reps if later.targets else ()
    params["targets"] = ", ".join(str(r) for r in next_reps)
    # The best may have left the window, or this workout is the first one at the weight: then
    # "the same goal" would not be true.
    moved = {"moved": 1} if next_reps and next_reps != targets.reps else {}

    def said(code: VerdictCode, **more: object) -> ExerciseVerdict:
        return ExerciseVerdict(code, params | {k: str(v) for k, v in more.items()})

    topped = min(reps) >= high
    if later.weight > weight:
        if min(reps) >= targets.ceiling:
            code = VerdictCode.RAISE
        elif later.main == Code.TOO_EASY:
            code = VerdictCode.RAISE_EASY
        else:
            code = VerdictCode.RAISE_NEXT
        return said(code, next=later.weight)
    if later.weight < weight:
        return said(VerdictCode.WEIGHT_DOWN, weight=later.weight)
    if topped:
        if pain or later.main in _CAREFUL:
            return said(VerdictCode.RAISE_HELD, why="pain" if pain else "sick")
        if Code.LIMIT_REACHED in (later.limit, later.main):
            return said(VerdictCode.RAISE_LIMIT, weight=weight)
        heavier = next((o for o in later.options if o.choice == Choice.WEIGHT), None)
        if later.main == Code.MORE_REPS and heavier is not None:
            ceiling = later.targets.ceiling if later.targets else targets.ceiling
            return said(VerdictCode.RAISE_BIG, base=high, next=heavier.weight, high=ceiling)
    if new_weight and min(reps) >= low:
        return said(VerdictCode.NEW_TAKEN, weight=weight, high=high)
    if first_time_with_it:
        return said(VerdictCode.NEW_FIRST, weight=weight)
    if min(reps) < low:
        return said(VerdictCode.MISSED, low=low, **moved)
    best = targets.short_best if short else targets.best
    if best is None:
        return None
    total = sum(min(r, targets.ceiling) for r in reps)
    if total > best:
        fewer = {"done": len(reps), "sets": sets} if short else {}
        return said(VerdictCode.GOAL_MET, total=total, more=total - best, **fewer)
    if total >= best - config.close_reps:
        # With pain or sickness the best is counted anew: it is the level kept, not a best.
        held = {"held": 1} if targets.mode == TargetMode.CAREFUL else {}
        close = {"less": best - total} if total < best else {}
        return said(VerdictCode.SAME, total=total, **held, **close)
    if later.targets is not None and later.targets.lowered:
        return said(VerdictCode.LOWERED)
    return said(VerdictCode.BELOW, **moved)
