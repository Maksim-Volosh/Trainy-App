"""More rest before the last set of an exercise, and when to suggest it."""

from app.domain.entities.exercise import ExerciseSettingsEntity
from app.domain.entities.preferences import CoachSettingsEntity
from app.engine.sets import dropped_on_last_set
from app.engine.types import Scheme, Session

# The drop has to be seen in the workout just done and in one of the two before it.
_EARLIER_WORKOUTS = 2
_MIN_SETS = 3


def is_on(coach: CoachSettingsEntity, own: ExerciseSettingsEntity | None) -> bool:
    """The exercise's own choice, then the profile's."""
    if own is not None and own.last_set_rest is not None:
        return own.last_set_rest
    return coach.last_set_rest


def extra_seconds(
    coach: CoachSettingsEntity,
    own: ExerciseSettingsEntity | None,
    done_sets: int,
    planned_sets: int | None,
) -> int:
    """The extra rest after the set just done, when the next one is the last of the plan."""
    if planned_sets is None or planned_sets < 2 or done_sets != planned_sets - 1:
        return 0
    return coach.last_set_rest_seconds if is_on(coach, own) else 0


def worth_suggesting(
    coach: CoachSettingsEntity,
    own: ExerciseSettingsEntity | None,
    planned_sets: int | None,
    done_sets: int,
    current: Session,
    earlier: tuple[Session, ...],
    scheme: Scheme,
    reps_low: int,
    reps_high: int,
) -> bool:
    """Whether to offer to turn the setting on, once the exercise is done."""
    if is_on(coach, own) or coach.last_set_rest_declined:
        return False
    if own is not None and own.last_set_rest is not None:
        return False  # the user has chosen for this exercise
    if planned_sets is None or planned_sets < _MIN_SETS or done_sets < planned_sets:
        return False
    if not dropped_on_last_set(current, scheme, reps_low, reps_high):
        return False
    return any(
        dropped_on_last_set(session, scheme, reps_low, reps_high)
        for session in earlier[-_EARLIER_WORKOUTS:]
    )
