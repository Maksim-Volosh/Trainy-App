from dataclasses import dataclass
from decimal import Decimal

ENGINE_VERSION = "31"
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
class WindowStep:
    """Compare this many latest workouts with as many before them; a change of `change` or more
    is growth (or decline), of `slow` or more is slow growth; None: too noisy to tell."""

    size: int
    change: Decimal
    slow: Decimal | None


@dataclass(frozen=True)
class EngineConfig:
    sets: int = 3
    # The light start of a new exercise, in kg; negative is help from the machine.
    light_compound: Decimal = Decimal(20)  # a barbell (the empty bar), machine or cable
    light_isolation: Decimal = Decimal(10)  # a barbell
    light_stack_isolation: Decimal = Decimal(5)  # a cable or machine: raises start from little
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
    tired_lighter: Decimal = Decimal("0.1")  # "no energy" today: a tenth less
    # This many latest workouts in a row with "no energy" named, none older than the days: rest.
    tired_streak: int = 3
    tired_streak_days: int = 14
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
    # Not done for this long, while the muscles worked: take the usual weight and no more;
    # for this long, a step or two under it.
    gap_hold_days: int = 56
    gap_ease_days: int = 168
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
    # This many repetitions above the range in every set: the weight is clearly too light,
    # it jumps by the estimated strength at once, up to this share.
    far_above_reps: int = 6
    far_above_cap: Decimal = Decimal("0.15")
    # Fewer sets than planned, all good, this many workouts running: ask to plan that many.
    fewer_sets_workouts: int = 3
    # The same repetitions far under the range this many workouts running, the weight not
    # falling: another style of training, the plan is asked about instead of lowering.
    other_range_workouts: int = 2
    # A step heavier than this share of the weight is a jump: repetitions grow first,
    # up to this many above the range.
    big_step: Decimal = Decimal("0.10")
    big_step_extra_reps: int = 3
    # A weight done within the range this lately, with no pause of the muscles or illness
    # since, is familiar: going back to it is no jump.
    familiar_days: int = 42
    # Records by estimated maximum (Epley) count only sets up to this many reps.
    estimate_max_reps: int = 12
    # The progress status. The strength of a set is Epley with the repetitions capped, sets
    # shorter than the minimum are left out. The typical result (the median of the best sets)
    # of the latest workouts is set against the same number of workouts before them; how many,
    # and how large a change counts, is told by the steps: the more workouts, the surer. A
    # change counts when it is about one and a half times the usual scatter of such a median
    # (the best set of a workout differs by 4 to 10 % from one workout to the next).
    status_min_reps: int = 3
    status_reps_cap: int = 15
    window_steps: tuple[WindowStep, ...] = (
        WindowStep(3, Decimal("0.08"), None),
        WindowStep(4, Decimal("0.07"), Decimal("0.04")),
        WindowStep(5, Decimal("0.06"), Decimal("0.03")),
        WindowStep(6, Decimal("0.055"), Decimal("0.025")),
    )
    # Both windows together must fit into this many days, else a smaller step is taken.
    window_days: int = 112
    # No status: not done for this long, or fewer workouts than the smallest step needs since
    # a pause of the exercise.
    status_stale_days: int = 42
    status_pause_days: int = 28
    # Standing still: since the typical result was first this close to today's; a plateau after
    # this long (shorter within the current stage).
    stuck_share: Decimal = Decimal("0.97")
    plateau_days: int = 84
    stage_plateau_days: int = 42
    # The first workouts after the pause of all training, at most this many, are not a point
    # to compare with when they are far below what the next ones show: the user was only
    # getting back into it.
    settle_workouts: int = 2
    settle_share: Decimal = Decimal("0.85")
    settle_look: int = 3
    # A weight is the user's own when one workout had this many sets in the range with it. One
    # among the latest few workouts is taken up again, if no pause longer than the gap lies
    # between them and today; after a pause the lighter weight is secured first.
    proven_sets: int = 2
    # Even targets: the goal is built from the best of this many latest full workouts at the
    # weight, looked for among this many latest ones and no older than `familiar_days`.
    target_window: int = 3
    target_lookback_workouts: int = 6
    # A workout this many repetitions (or one a set, if more) under the best before it is weak;
    # two weak ones running bring the goal down.
    weak_gap_min: int = 2
    # A workout at most this many repetitions under the best is a level held, not a bad day.
    close_reps: int = 1
    # The weight goes up with this many repetitions missing at the top in all, no set short of it
    # by more than one, when at least this many sets are planned; one more missing: by a button.
    raise_missing: int = 1
    raise_missing_sets: int = 3
    # Close to the top (at most this many repetitions a set short of it, less one in all) for
    # this many workouts with no new best: a heavier weight is offered, never taken on its own.
    near_top_missing: int = 2
    stuck_workouts: int = 4
    stuck_lookback: int = 8
    # At any level, every time this many workouts running brought no new best: what to change.
    stalled_workouts: int = 6
    # Repetitions at one weight over the latest workouts: the trend that softens the status.
    reps_trend_sessions: int = 6
    reps_trend_up: int = 1
    reps_trend_down: int = 2
    proven_workouts: int = 4
    proven_lookback: int = 8
    proven_gap_days: int = 14
    # Standing still this long with regular training asks for one more set, and this long
    # for a similar exercise instead.
    change_sets_days: int = 28
    change_replace_days: int = 84
    # The likely reasons of standing still, counted from the log.
    reason_limit: int = 3
    reason_workouts_per_week: Decimal = Decimal(2)
    reason_gap_days: int = 14
    reason_exercise_per_week: Decimal = Decimal("0.75")
    # Below this many sets a week of its muscle in the active program an exercise is likely too
    # little worked; the same lower bound as the usual 4-10 sets a week of the knowledge base.
    reason_planned_sets: Decimal = Decimal(4)
    reason_weight_turns: int = 2
    reason_planned_percent: int = 80
    reason_planned_workouts: int = 3
    # Assumed where the exercise is done with the body weight and the user never told it.
    unknown_body_weight: Decimal = Decimal(70)
    # The line of the level in the exercise card needs this many workouts.
    trend_min_workouts: int = 4
    # Blue records count from the first workout after this many days without the exercise.
    record_break_days: int = 28
    # A single workout at no more than this share of the weight before it was a light day.
    light_day_share: Decimal = Decimal("0.85")
    # During a workout: a set at the first working weight with this share of its reps or
    # less asks for a longer rest, if the rest was shorter than the limit; with the lower
    # share after a long rest, the exercise is enough for today.
    drop_share: Decimal = Decimal("0.7")
    severe_drop_share: Decimal = Decimal("0.6")
    drop_rest_seconds: int = 150
    # After a sharp drop, up to this many repetitions (and under the range) a lighter weight is
    # offered next to the rest; under very_low_reps a two-step lighter one is offered as well.
    lighter_offer_reps: int = 6
    # A set this many repetitions under the bottom of the range or worse: the next weight is
    # worked out from the estimated maximum, not taken one step down (a single at the limit
    # says nothing about a set of eight). One drop is never deeper than this share of the weight.
    far_miss_reps: int = 4
    # A weight just added by the suggestion: this many reps under the bottom are getting used
    # to it, not a reason to lower it during the workout.
    new_weight_slack_reps: int = 2
    # Three repetitions under the bottom: two steps down for safety, not one.
    two_steps_miss_reps: int = 3
    far_miss_max_drop: Decimal = Decimal("0.30")
    very_low_reps: int = 4
    rest_more_seconds: int = 60
    # A set to failure still in the range, this many reps under the first one: the user is
    # offered a longer rest, a lighter weight or the same one, not told to go lighter.
    choice_drop_reps: int = 2
    # The time of a set itself, taken off the time between two records to get the rest;
    # also what a set adds to the length of a day.
    set_seconds: int = 45
    # A usual run or bike when the program gave no goal for it, in seconds.
    cardio_seconds: int = 1200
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
    # A light week: this much off the usual weight and a set less where there are more than
    # the least. A product choice: studies show no best size of it.
    light_week_percent: Decimal = Decimal(10)
    light_week_min_sets: int = 2
    # It is offered after this many full weeks running with as many workouts each, again no
    # sooner than in this many days, and never to somebody this new to training.
    light_week_after_weeks: int = 6
    light_week_workouts: int = 2
    light_week_ask_again_days: int = 14
    light_week_newcomer_days: int = 90
