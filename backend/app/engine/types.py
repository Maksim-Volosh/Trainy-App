from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum


class Kind(StrEnum):
    WORK = "work"
    WARMUP = "warmup"
    DROP = "drop"
    FAILURE = "failure"


class Scheme(StrEnum):
    STRAIGHT = "straight"
    PYRAMID = "pyramid"


class Progression(StrEnum):
    REPS = "reps"  # add weight once every set reaches the top of the range
    EVERY = "every"  # add weight whenever every set was done


class BreakReason(StrEnum):
    REST = "rest"
    BUSY = "busy"
    SICK = "sick"
    INJURY = "injury"


class Rule(StrEnum):
    FIRST_TIME = "first_time"
    DOUBLE_PROGRESSION = "double_progression"
    RESERVE = "reserve"
    FAILURE = "failure"
    BREAK = "break"
    ADJUST = "adjust"


class Code(StrEnum):
    """Why the weight is what it is; texts are templates in the interface."""

    FIRST_TIME = "first_time"
    TOP_REACHED = "top_reached"
    TOP_STEADY = "top_steady"
    ADD_REPS = "add_reps"
    ALL_DONE = "all_done"
    LIMIT_REACHED = "limit_reached"
    TOO_EASY = "too_easy"
    MISSED_ONCE = "missed_once"
    MISSED_TWICE = "missed_twice"
    ROTATION_HOLD = "rotation_hold"
    BREAK_HOLD = "break_hold"
    BREAK_REDUCE = "break_reduce"
    RETURNING = "returning"
    SHORT_SICK = "short_sick"
    SHORT_INJURY = "short_injury"
    INJURY_WARNING = "injury_warning"
    TOO_HEAVY = "too_heavy"
    OFFER_MORE = "offer_more"
    MORE_REPS = "more_reps"
    OFF_RANGE = "off_range"
    TOOK_WEIGHT = "took_weight"


class Flag(StrEnum):
    LOW_DATA = "low_data"
    AFTER_BREAK = "after_break"
    INJURY = "injury"


@dataclass(frozen=True)
class SetFact:
    kind: Kind
    weight: Decimal  # negative for assistance
    reps: int
    reps_in_reserve: int | None = None


@dataclass(frozen=True)
class Session:
    day: date
    sets: tuple[SetFact, ...]


@dataclass(frozen=True)
class Target:
    scheme: Scheme
    sets: int
    reps_low: int
    reps_high: int
    progression: Progression = Progression.REPS


@dataclass(frozen=True)
class Addons:
    reserve: bool = True
    breaks: bool = True
    adjust: bool = True


@dataclass(frozen=True)
class Facts:
    history: tuple[Session, ...]  # oldest first
    target: Target
    step: Decimal
    today: date
    break_reason: BreakReason = BreakReason.REST
    addons: Addons = field(default_factory=Addons)
    # Days on which the exercise's muscles were loaded by anything; sorted.
    muscle_days: tuple[date, ...] = ()
    # Workouts the user came to after sickness or an injury.
    unwell_days: tuple[date, ...] = ()


@dataclass(frozen=True)
class LeadIn:
    weight: Decimal
    reps: int


@dataclass(frozen=True)
class Reason:
    rule: Rule
    code: Code
    weight: Decimal | None  # the suggestion after this rule
    params: dict[str, str] = field(default_factory=dict)


class Choice(StrEnum):
    BOLD = "bold"  # a bigger jump than one step
    WEIGHT = "weight"  # add the step now instead of more repetitions
    STRENGTH = "strength"  # what a set far heavier than usual says the user can do


@dataclass(frozen=True)
class Option:
    """Another weight the user may take instead of the suggested one."""

    choice: Choice
    weight: Decimal
    reps_high: int | None = None  # where the range changes with the choice


@dataclass(frozen=True)
class Suggestion:
    weight: Decimal | None
    reps_low: int
    reps_high: int
    sets: int
    scheme: Scheme
    lead_ins: tuple[LeadIn, ...]
    reasons: tuple[Reason, ...]
    flags: tuple[Flag, ...]
    options: tuple[Option, ...] = ()
