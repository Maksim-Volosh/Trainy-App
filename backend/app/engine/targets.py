"""Even targets: the repetitions of every set, built from what was done of late.

The weight is chosen by the other rules; here only the repetitions asked for and what is
said about them (docs/progression_plan.md).
"""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.engine.config import EngineConfig
from app.engine.rules import planned_sets, rest_of_muscles, set_total, stuck_streak
from app.engine.sets import counted_sets, working_weight
from app.engine.types import (
    Code,
    Facts,
    Flag,
    Progression,
    Reason,
    Rule,
    Scheme,
    Session,
    SetFact,
    SetTargets,
    TargetMode,
)

_CAREFUL = (Code.SHORT_SICK, Code.SHORT_INJURY, Code.PAIN_HOLD, Code.READINESS_HOLD)


@dataclass(frozen=True)
class _Done:
    day: date
    total: int
    excused: bool
    filled: bool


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
    """Up to three latest full workouts at the weight, oldest first; without any, the latest
    short one with its missing sets taken as the last one done."""
    target = facts.target
    oldest = facts.today - timedelta(days=config.familiar_days)
    excused = {*facts.excused_days, *facts.unwell_days}
    full: dict[date, _Done] = {}
    short: _Done | None = None
    for session in _since_reset(facts, config)[-config.target_lookback_workouts :]:
        if session.day < oldest or _weight_of(session, facts) != weight:
            continue
        total, done = set_total(session, facts, ceiling)
        if done >= target.sets:
            # Of two workouts on one day the better one stands for it.
            if session.day not in full or total >= full[session.day].total:
                full[session.day] = _Done(session.day, total, session.day in excused, False)
        elif done:
            last = min(planned_sets(session, facts)[-1].reps, ceiling)
            filled = total + last * (target.sets - done)
            short = _Done(session.day, filled, session.day in excused, True)
    window = [full[day] for day in sorted(full)][-config.target_window :]
    return window or ([short] if short else [])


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
        )
    best, lowered = _basis(window, max(config.weak_gap_min, target.sets))
    goal = best if careful else min(best + 1, target.sets * ceiling)
    return SetTargets(
        mode=TargetMode.CAREFUL if careful else TargetMode.GROW,
        reps=split(goal, target.sets, target.reps_low),
        ceiling=ceiling,
        goal=goal,
        best=best,
        basis=tuple(done.day for done in window),
        lowered=lowered,
        filled=any(done.filled for done in window),
        open_last=not careful,
        stale=stuck_streak(_since_reset(facts, config), facts, weight, ceiling, config),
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
