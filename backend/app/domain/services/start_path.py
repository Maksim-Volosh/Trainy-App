"""The path to the first review: ten steps a newcomer takes, worked out from what is already true.

A step is done by the data (an import, a program, a workout), never ticked by hand. The step
that comes next depends on the experience: someone who has trained for years gains most from
bringing the history, a beginner from the first workout.
"""

from datetime import date, timedelta

from app.domain.entities.preferences import Experience
from app.domain.entities.start_path import (
    IconState,
    Milestone,
    PathFacts,
    PathState,
    PathStep,
    StartPath,
    StepId,
    StepState,
)

MILESTONES = {
    StepId.HELLO: Milestone.BASE,
    StepId.PROFILE: Milestone.BASE,
    StepId.PROGRAM: Milestone.BASE,
    StepId.HISTORY: Milestone.BASE,
    StepId.ICON: Milestone.BASE,
    StepId.FIRST_WORKOUT: Milestone.TRAINING,
    StepId.ARTICLE: Milestone.TRAINING,
    StepId.SECOND_WORKOUT: Milestone.TRAINING,
    StepId.REMINDER: Milestone.TRAINING,
    StepId.REVIEW: Milestone.REVIEW,
}
# The order of the list and of the milestones.
_STEPS = tuple(MILESTONES)
_BEGINNER_ORDER = (
    StepId.PROGRAM,
    StepId.FIRST_WORKOUT,
    StepId.ARTICLE,
    StepId.SECOND_WORKOUT,
    StepId.REMINDER,
    StepId.PROFILE,
    StepId.HISTORY,
    StepId.ICON,
)
_EXPERIENCED_ORDER = (
    StepId.HISTORY,
    StepId.PROGRAM,
    StepId.FIRST_WORKOUT,
    StepId.PROFILE,
    StepId.ARTICLE,
    StepId.SECOND_WORKOUT,
    StepId.REMINDER,
    StepId.ICON,
)
# These make sense only after the first workout.
_AFTER_FIRST = {StepId.ARTICLE, StepId.SECOND_WORKOUT, StepId.REMINDER}
# Not offered as a step to put off: they are not a choice.
SKIPPABLE = frozenset(_BEGINNER_ORDER)
# The card goes by itself after this many days, and a finished one after these.
FADE_DAYS = 30
FINISHED_DAYS = 7


def _done(facts: PathFacts, state: PathState) -> set[StepId]:
    done = set()
    if facts.onboarded:
        done.add(StepId.HELLO)
    if facts.experience is not None and facts.has_body_weight:
        done.add(StepId.PROFILE)
    if facts.has_program:
        done.add(StepId.PROGRAM)
    if facts.imported_workouts > 0 or state.history_none:
        done.add(StepId.HISTORY)
    if state.icon == IconState.ADDED:
        done.add(StepId.ICON)
    if facts.own_workouts >= 1:
        done.add(StepId.FIRST_WORKOUT)
    if facts.lessons_read >= 1:
        done.add(StepId.ARTICLE)
    if facts.own_workouts >= 2:
        done.add(StepId.SECOND_WORKOUT)
    if facts.reminder_on:
        done.add(StepId.REMINDER)
    if facts.review_ready:
        done.add(StepId.REVIEW)
    return done


def _next(
    facts: PathFacts, done: set[StepId], skipped: set[StepId], listed: set[StepId]
) -> StepId | None:
    experienced = facts.experience not in (None, Experience.BEGINNER)
    for step in _EXPERIENCED_ORDER if experienced else _BEGINNER_ORDER:
        if step not in listed or step in done or step in skipped:
            continue
        if step in _AFTER_FIRST and StepId.FIRST_WORKOUT not in done:
            continue
        return step
    return None


def build_path(
    facts: PathFacts, state: PathState, review_workouts: int, first_view: bool = False
) -> StartPath:
    """`state.seen` is what the user was told about; on the first view all of it is."""
    done = _done(facts, state)
    skipped = {StepId(s) for s in state.skipped if s in StepId} - done
    # The icon is left out where the phone cannot do it.
    listed = {s for s in _STEPS if not (s == StepId.ICON and state.icon == IconState.UNSUPPORTED)}
    following = _next(facts, done, skipped, listed)
    steps = []
    for step in _STEPS:
        if step not in listed:
            continue
        if step in done:
            current = StepState.DONE
        elif step in skipped:
            current = StepState.SKIPPED
        elif step == following:
            current = StepState.NEXT
        else:
            current = StepState.AHEAD
        steps.append(PathStep(step, MILESTONES[step], current))
    reached = tuple(
        m
        for m in Milestone
        if all(s.state in (StepState.DONE, StepState.SKIPPED) for s in steps if s.milestone == m)
    )
    news = (
        ()
        if first_view
        else tuple(
            s.id for s in steps if s.state == StepState.DONE and s.id.value not in state.seen
        )
    )
    celebrate = next((m for m in reached if m.value not in state.celebrated), None)
    finished = StepId.REVIEW in done and following is None
    return StartPath(
        steps=tuple(steps),
        done=sum(s.state == StepState.DONE for s in steps),
        total=len(steps),
        next_id=following,
        milestones_done=reached,
        news=news,
        celebrate=None if first_view else celebrate,
        intro=first_view,
        finished=finished,
        own_workouts=facts.own_workouts,
        workouts_to_review=max(0, review_workouts - facts.best_exercise_workouts),
    )


def visible(state: PathState, today: date) -> bool:
    """Whether the card is shown at all: not hidden, not faded, not finished a week ago."""
    if state.hidden:
        return False
    if state.first_seen_on is not None and today > state.first_seen_on + timedelta(days=FADE_DAYS):
        return False
    return not (
        state.finished_on is not None and today > state.finished_on + timedelta(days=FINISHED_DAYS)
    )
