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


class WeightType(StrEnum):
    TOTAL = "total"
    PER_DUMBBELL = "per_dumbbell"
    ADDED = "added"  # on top of the body weight
    ASSISTED = "assisted"  # negative: how much the machine helps


class Rule(StrEnum):
    FIRST_TIME = "first_time"
    DOUBLE_PROGRESSION = "double_progression"
    RESERVE = "reserve"
    FAILURE = "failure"
    BREAK = "break"
    ADJUST = "adjust"
    PAIN = "pain"
    READINESS = "readiness"
    BOUNDS = "bounds"
    LIGHT_WEEK = "light_week"


class Code(StrEnum):
    """Why the weight is what it is; texts are templates in the interface."""

    FIRST_TIME = "first_time"
    FIRST_TIME_LIGHT = "first_time_light"
    PROBE_UP = "probe_up"
    PROBE_FOUND = "probe_found"
    TOP_REACHED = "top_reached"
    ADD_REPS = "add_reps"
    PROVEN = "proven"  # a heavier weight of the latest workouts is taken up again
    SECURE_FIRST = "secure_first"  # there was a heavier one, but a pause lies after it
    SETS_SHORT = "sets_short"  # the sets done reached the top, but not all planned ones
    ALL_DONE = "all_done"
    LIMIT_REACHED = "limit_reached"
    TOO_EASY = "too_easy"
    MISSED_ONCE = "missed_once"
    MISSED_TWICE = "missed_twice"
    MISSED_GROWING = "missed_growing"  # a new weight missed again, but with more reps: kept
    NEW_WEIGHT_AGAIN = "new_weight_again"  # a new weight missed once: tried a second time
    NEW_WEIGHT_BACK = "new_weight_back"  # a new weight missed twice, no growth: the former one
    MISSED_FAR = "missed_far"  # the sets fell far under the range: two steps down at once
    ROTATION_HOLD = "rotation_hold"
    LONG_GAP_HOLD = "long_gap_hold"  # long since this exercise, muscles worked: usual weight
    LONG_GAP_EASE = "long_gap_ease"  # very long since it: a step or two under the usual weight
    BREAK_HOLD = "break_hold"
    BREAK_REDUCE = "break_reduce"
    BREAK_REDUCE_PERSONAL = "break_reduce_personal"
    RETURNING = "returning"
    SHORT_SICK = "short_sick"
    SHORT_INJURY = "short_injury"
    INJURY_WARNING = "injury_warning"
    TOO_HEAVY = "too_heavy"
    OFFER_MORE = "offer_more"
    GOAL_KEPT = "goal_kept"  # a lighter easy set than advised: the advised goal stands
    MORE_REPS = "more_reps"
    OFF_RANGE = "off_range"
    TOOK_WEIGHT = "took_weight"
    PAIN_HOLD = "pain_hold"
    READINESS_HOLD = "readiness_hold"
    BOLD_BY_ANSWER = "bold_by_answer"
    OTHER_RANGE = "other_range"  # works far under the range on purpose: asked to plan it
    FAR_ABOVE = "far_above"  # far more repetitions than the range: a jump by strength
    AT_FLOOR = "at_floor"
    NO_HELP = "no_help"
    NEW_WEIGHT_OK = (
        "new_weight_ok"  # a new weight: a few reps under the range is getting used to it
    )
    REST_MORE = "rest_more"
    EASY_LATER = "easy_later"  # an easy set: the weight is judged after all of them
    AHEAD = "ahead"  # more than the target of the set
    ABOVE_CEILING = "above_ceiling"  # more repetitions than are ever needed
    ENOUGH_FOR_TODAY = "enough_for_today"
    LIGHT_WEEK = "light_week"  # a week of rest taken on purpose: less than the usual weight
    KEEP_RESERVE = "keep_reserve"  # a set to the limit in such a week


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
    imported: bool = False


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
class PastExercise:
    """One exercise as it was done, with the days its muscles were loaded."""

    sessions: tuple[Session, ...]  # oldest first
    muscle_days: tuple[date, ...]  # sorted


@dataclass(frozen=True)
class PersonalBreak:
    """What the user lost over their own past pauses."""

    loss: Decimal  # share of the estimated maximum, never below 0
    returns: int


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
    weight_type: WeightType = WeightType.TOTAL
    # The exercise hurt and the limit on it is still on.
    pain: bool = False
    # The user said they do not feel up to much today.
    readiness_low: bool = False
    # The user said the last workout with this exercise was easier than usual.
    felt_easier_last: bool = False
    personal_break: PersonalBreak | None = None
    # Where to start with an exercise never done; None leaves the choice to the user.
    light_start: Decimal | None = None
    # Asked about another style, the user kept the range: a weight for it is worked out.
    range_kept: bool = False
    # The day the pain was marked: the weight goes no higher than the one worked with before.
    pain_since: date | None = None
    # Body weight for weight on top of it or help: what strength is worked out with.
    body: Decimal | None = None
    # The user follows even targets for this exercise.
    even_targets: bool = False
    # Days that are never counted as weak: the user felt unwell, short of time or it hurt.
    excused_days: tuple[date, ...] = ()
    # Workouts of light weeks with this exercise. They are not in the history, for they say
    # nothing about strength, but the exercise was not left alone either.
    light_days: tuple[date, ...] = ()
    # Today belongs to a light week; the weight goes no lower than the floor.
    light_week: bool = False
    light_floor: Decimal | None = None

    @property
    def last_done(self) -> date:
        return max((self.history[-1].day, *self.light_days))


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
    CAREFUL = "careful"  # one step, where the bold jump became the suggestion
    STUCK = "stuck"  # close to the top, or for long: try the next step, or stay


@dataclass(frozen=True)
class Option:
    """Another weight the user may take instead of the suggested one."""

    choice: Choice
    weight: Decimal
    reps_high: int | None = None  # where the range changes with the choice


class TargetMode(StrEnum):
    GROW = "grow"  # one repetition more than the best of late
    NEW = "new"  # nothing done at this weight lately: from the bottom of the range
    CAREFUL = "careful"  # pain, sickness or not up to much: the level is kept


@dataclass(frozen=True)
class SetTargets:
    """The repetitions asked of every set of a straight scheme."""

    mode: TargetMode
    reps: tuple[int, ...]
    ceiling: int  # no set needs more than this
    goal: int | None  # the sum of the sets; None with nothing to build it from
    best: int | None
    basis: tuple[date, ...]  # the workouts the goal is built from
    lowered: bool  # two weak workouts running
    filled: bool  # built from workouts with fewer sets than planned
    open_last: bool  # more than asked is welcome, the last set to the limit
    stale: int  # workouts near the top with no new best
    stalled: int  # workouts at any level with no new best, told every few of them; otherwise 0
    near_top: bool  # the latest workout all but reached the top: the next weight by choice
    # The user keeps doing fewer sets than planned: how many, and their best sum of late.
    short_sets: int | None
    short_best: int | None


class VerdictCode(StrEnum):
    """What came of an exercise once all its sets are done; only with even targets."""

    RAISE = "raise"  # every set at the ceiling: the next weight
    RAISE_EASY = "raise_easy"  # the next weight for the reserve left
    RAISE_NEXT = "raise_next"  # heavier next time by another rule, such as after a break
    RAISE_LIMIT = "raise_limit"  # at the top with nothing left: once more
    RAISE_BIG = "raise_big"  # a big step: more repetitions or the weight by choice
    RAISE_HELD = "raise_held"  # pain or sickness holds the weight
    NEW_TAKEN = "new_taken"
    NEW_FIRST = "new_first"
    WEIGHT_DOWN = "weight_down"
    MISSED = "missed"  # a set under the range
    GOAL_MET = "goal_met"
    SAME = "same"  # as the best
    LOWERED = "lowered"  # weak again: the next goal is nearer
    BELOW = "below"


@dataclass(frozen=True)
class ExerciseVerdict:
    code: VerdictCode
    params: dict[str, str]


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
    # The code whose text explains the weight.
    main: Code = Code.FIRST_TIME
    # What progression would have given, when a limit made it lighter.
    would_be: Decimal | None = None
    limit: Code | None = None
    targets: SetTargets | None = None  # only with even targets on
