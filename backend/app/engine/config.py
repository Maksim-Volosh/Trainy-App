from dataclasses import dataclass
from decimal import Decimal

ENGINE_VERSION = "10"


@dataclass(frozen=True)
class BreakStep:
    """Load reduction in percent for a break of at least `days`, by reason."""

    days: int
    rest: Decimal
    sick: Decimal
    injury: Decimal


@dataclass(frozen=True)
class EngineConfig:
    sets: int = 3
    compound_reps: tuple[int, int] = (8, 12)
    isolation_reps: tuple[int, int] = (8, 12)
    heavy_reps: tuple[int, int] = (6, 10)  # the heavy set of a pyramid
    # Lead-in sets of a pyramid: share of the heavy weight and repetitions.
    lead_ins: tuple[tuple[Decimal, int], ...] = ((Decimal("0.6"), 12), (Decimal("0.8"), 10))
    # All sets this easy: add weight early. During a workout: enough at the top of the range.
    easy_reps_in_reserve: int = 3
    very_easy_reps_in_reserve: int = 4  # during a workout: enough from the middle of it
    # Warm-up sets before the first exercise on a muscle: share of the working weight and
    # repetitions; none below this working weight.
    warmups: tuple[tuple[Decimal, int], ...] = ((Decimal("0.5"), 8), (Decimal("0.75"), 4))
    warmup_min_weight: Decimal = Decimal(20)
    # Below this a pause changes nothing, even after sickness or an injury.
    break_days: int = 7
    # A pause of the muscles for rest or being busy counts from this long: a workout
    # moved by a few days is an ordinary week.
    muscle_break_days: int = 10
    # An exercise left out this long, while its muscles worked, is not progressed.
    exercise_break_days: int = 14
    # From this long a pause, sickness or an injury already means not adding weight.
    short_break_days: int = 4
    breaks: tuple[BreakStep, ...] = (
        BreakStep(7, Decimal(0), Decimal(5), Decimal(10)),
        BreakStep(14, Decimal(5), Decimal(10), Decimal(15)),
        BreakStep(21, Decimal(10), Decimal(15), Decimal(20)),
        BreakStep(36, Decimal(20), Decimal(25), Decimal(30)),
    )
    # How many workouts after a break may still add weight on the way back.
    return_workouts: int = 6
    # "Clearly easier than usual": reps above the range with at least this many left.
    overachieve_reserve: int = 2
    # During a workout, this many reps above the range is a reason to offer more weight.
    offer_extra_reps: int = 2
    # The bold offer after an easy workout: aim the middle of the range with this many
    # repetitions left, and never add more than this share at once.
    bold_reserve: int = 2
    bold_cap: Decimal = Decimal("0.10")
    # Every set at the top of the range with no drop: two steps at once, if they add no
    # more than this share of the weight.
    steady_cap: Decimal = Decimal("0.10")
    # A step heavier than this share of the weight is a jump: repetitions grow first,
    # up to this many above the range.
    big_step: Decimal = Decimal("0.10")
    big_step_extra_reps: int = 3
    # A weight done within the range this lately, with no pause of the muscles or illness
    # since, is familiar: going back to it is no jump.
    familiar_days: int = 42
    # Records by estimated maximum (Epley) count only sets up to this many reps.
    estimate_max_reps: int = 12
    # A plateau: this many workouts without a break, no heavier weight and the
    # estimated maximum grown by less than this share.
    plateau_workouts: int = 5
    plateau_growth: Decimal = Decimal("0.02")
    # Blue records count from the first workout after a pause of the muscles this long.
    record_break_days: int = 14
    # The progress status starts again only after a break this long.
    status_break_days: int = 21
