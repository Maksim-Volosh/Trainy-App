"""Why an exercise is likely not growing: only facts counted from the log.

Sleep, food, technique and effort are not in it, so nothing is said about them.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

from app.engine.config import EngineConfig


class ReasonCode(StrEnum):
    BREAK = "break"
    IRREGULAR = "irregular"
    RARE = "rare"
    VOLUME = "volume"
    JUMPS = "jumps"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class StageFacts:
    """None where a fact is about one exercise and none is meant, or is unknown."""

    pause_days: int | None  # the pause the stage started after
    start: date | None
    per_week: Decimal  # workouts
    longest_gaps: tuple[int, ...]  # days between workouts, longest first
    weeks: int
    done: int | None  # workouts with the exercise
    muscle: str | None  # its main muscle
    planned_sets: Decimal | None  # of that muscle, per week by the active program
    weights: tuple[Decimal, ...]  # the weight of the best set, latest workouts, oldest first
    planned_share: int | None  # percent of the planned day that gets done
    regained: bool  # the best set from before the pause
    paused_on: date | None = None  # the last workout before the pause
    longest_gap: tuple[date, date] | None = None  # from the workout before it to the one after


@dataclass(frozen=True)
class Reason:
    code: ReasonCode
    count: int | None = None
    total: int | None = None
    value: Decimal | None = None
    muscle: str | None = None
    day: date | None = None
    since: date | None = None  # where the pause the reason speaks of began


def reasons(facts: StageFacts, config: EngineConfig) -> tuple[Reason, ...]:
    """The most important first, as many as the config allows."""
    found: list[Reason] = []
    if facts.pause_days is not None and not facts.regained:
        found.append(
            Reason(ReasonCode.BREAK, count=facts.pause_days, day=facts.start, since=facts.paused_on)
        )
    longest = facts.longest_gaps[0] if facts.longest_gaps else 0
    if facts.per_week < config.reason_workouts_per_week or longest >= config.reason_gap_days:
        gap = facts.longest_gap
        found.append(
            Reason(
                ReasonCode.IRREGULAR,
                value=facts.per_week,
                count=longest,
                total=facts.longest_gaps[1] if len(facts.longest_gaps) > 1 else None,
                since=gap[0] if gap else None,
                day=gap[1] if gap else None,
            )
        )
    if facts.done is not None and facts.done < facts.weeks * config.reason_exercise_per_week:
        found.append(Reason(ReasonCode.RARE, count=facts.done, total=facts.weeks))
    if facts.planned_sets is not None and facts.planned_sets < config.reason_planned_sets:
        found.append(Reason(ReasonCode.VOLUME, value=facts.planned_sets, muscle=facts.muscle))
    changes = [b - a for a, b in zip(facts.weights, facts.weights[1:], strict=False)]
    up, down = sum(c > 0 for c in changes), sum(c < 0 for c in changes)
    if min(up, down) >= config.reason_weight_turns:
        found.append(Reason(ReasonCode.JUMPS, count=up, total=down))
    if facts.planned_share is not None and facts.planned_share < config.reason_planned_percent:
        found.append(Reason(ReasonCode.SKIPPED, count=facts.planned_share))
    return tuple(found[: config.reason_limit])
