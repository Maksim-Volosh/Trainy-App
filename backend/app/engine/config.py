from dataclasses import dataclass
from decimal import Decimal

ENGINE_VERSION = "18"
# In an imported workout a set lighter than this share of the heaviest one of the exercise
# that day was a warm-up: FitNotes does not mark them.
IMPORT_WARMUP_SHARE = Decimal("0.6")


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
    # The light start of a new exercise, in kg; negative is help from the machine.
    light_compound: Decimal = Decimal(20)  # a barbell (the empty bar), machine or cable
    light_isolation: Decimal = Decimal(10)
    light_dumbbell: Decimal = Decimal(5)
    light_assisted: Decimal = Decimal(-40)
    # Looking for the working weight: the next set is heavier by this share, but by no
    # fewer steps than these; a set with this much left or less settles it.
    probe_share: Decimal = Decimal("0.25")
    probe_steps_compound: int = 2
    probe_steps_isolation: int = 1
    probe_found_reserve: int = 3
    # "Make it easier" after pain: the share taken off the working weight.
    pain_lighter: Decimal = Decimal("0.2")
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
    # After sickness, from this long a pause means not adding weight.
    break_days: int = 7
    # An exercise left out this long, while its muscles worked, is not progressed.
    exercise_break_days: int = 14
    # The user is asked why they were away from this many days on, and only when that is
    # clearly longer than the median of their latest gaps between workouts.
    pause_days: int = 7
    pause_ratio: Decimal = Decimal("1.5")
    pause_gaps: int = 8
    pause_min_gaps: int = 4  # with fewer, pause_days alone decides
    # This many returns after a pause of the muscles tell how the user comes back.
    personal_returns: int = 3
    # From this long a pause on the table applies, whatever the earlier pauses showed.
    personal_max_days: int = 90
    # The way back to the weight from before a break lasts this many workouts after it.
    return_workouts: int = 4
    # The first step is also what counts as a break of the muscles.
    breaks: tuple[BreakStep, ...] = (
        BreakStep(21, Decimal(5), Decimal(10), Decimal(10)),
        BreakStep(42, Decimal(10), Decimal(15), Decimal(15)),
        BreakStep(90, Decimal(15), Decimal(20), Decimal(20)),
        BreakStep(180, Decimal(25), Decimal(30), Decimal(30)),
    )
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
    # A plateau: this many workouts without a break, spanning at least these days, with
    # the estimated maximum grown by less than this share and no more reps at any weight.
    plateau_workouts: int = 5
    plateau_days: int = 21
    plateau_growth: Decimal = Decimal("0.02")
    # The trend of an exercise: how far back it looks, how many workouts it needs and
    # how many at each end are compared; a change below plateau_growth is no change.
    trend_days: int = 91
    trend_min_workouts: int = 4
    trend_edge: int = 3
    # Blue records count from the first workout after a pause of the muscles this long.
    record_break_days: int = 14
    # The progress status starts again only after a break this long.
    status_break_days: int = 21
    # And when the exercise itself was left this long, whatever its muscles did.
    status_gap_days: int = 42
    # Progress counts the sets at least this strong against the best one of the workout
    # (Epley); growth in repetitions needs a set this close to the earlier best.
    hard_share: Decimal = Decimal("0.9")
    # A single workout at no more than this share of the weight before it was a light day.
    light_day_share: Decimal = Decimal("0.85")
    # During a workout: a set at the first working weight with this share of its reps or
    # less asks for a longer rest, if the rest was shorter than the limit; with the lower
    # share after a long rest, the exercise is enough for today.
    drop_share: Decimal = Decimal("0.7")
    severe_drop_share: Decimal = Decimal("0.6")
    drop_rest_seconds: int = 150
    rest_more_seconds: int = 60
    # The time of a set itself, taken off the time between two records to get the rest;
    # also what a set adds to the length of a day.
    set_seconds: int = 45
    # The estimate of a day: going to the next exercise, a warm-up with its rest, and the
    # whole workout. Product values, made honest for a user by their own factor.
    transition_seconds: int = 90
    warmup_set_seconds: int = 60
    overhead_seconds: int = 180
    # The factor is the median of real to estimated length, from this many workouts on.
    factor_min_workouts: int = 3
    factor_limits: tuple[float, float] = (0.8, 1.5)
    # When time is short: the rest of compound and isolation exercises, and the sets.
    short_rest_compound: int = 120
    short_rest_isolation: int = 75
    short_sets: int = 2
    pair_rest_seconds: int = 120  # after both exercises of a superset
