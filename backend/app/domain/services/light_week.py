"""A light week: a calendar week of the same workouts with less load.

The user turns it on; the app only offers it. It ends by itself on Sunday, and only the
workouts started while it is on are light.
"""

from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal

from app.domain.entities.exercise import Equipment, ExerciseEntity, WeightType
from app.domain.entities.preferences import CoachSettingsEntity, Experience, LightWeekState
from app.domain.entities.program import ProgramEntity
from app.domain.entities.workout import WarmupMode, WorkoutEntity
from app.engine.config import EngineConfig

_WEEK = timedelta(weeks=1)


def monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def is_light(state: LightWeekState, day: date) -> bool:
    return state.week == monday(day)


def light_sets(sets: int, config: EngineConfig) -> int:
    return sets - 1 if sets > config.light_week_min_sets else sets


def light_warmup(mode: WarmupMode | None) -> WarmupMode:
    return WarmupMode.NONE if mode == WarmupMode.NONE else WarmupMode.ONE


def lighten_program(program: ProgramEntity, config: EngineConfig) -> ProgramEntity:
    """The program as it is done in a light week."""
    return replace(
        program,
        days=tuple(
            replace(
                day,
                exercises=tuple(
                    replace(
                        named,
                        plan=replace(
                            named.plan,
                            sets=light_sets(named.plan.sets, config),
                            warmup=light_warmup(named.plan.warmup),
                        ),
                    )
                    for named in day.exercises
                ),
            )
            for day in program.days
        ),
    )


def worth_offering(
    workouts: list[WorkoutEntity],
    state: LightWeekState,
    experience: Experience | None,
    today: date,
    config: EngineConfig,
) -> bool:
    """Weeks of steady training with no rest; workouts are oldest first."""
    this_week = monday(today)
    if state.week is not None and state.week >= this_week:
        return False
    if (
        state.declined_on is not None
        and (today - state.declined_on).days < config.light_week_ask_again_days
    ):
        return False
    done = [w for w in workouts if any(item.sets for item in w.exercises)]
    if not done:
        return False
    new = (today - done[0].performed_on).days < config.light_week_newcomer_days
    if new and experience in (None, Experience.BEGINNER):
        return False
    for number in range(1, config.light_week_after_weeks + 1):
        start = this_week - number * _WEEK
        week = [w for w in done if start <= w.performed_on < start + _WEEK]
        days = {w.performed_on for w in week}
        if len(days) < config.light_week_workouts or any(w.light_week for w in week):
            return False
    return True


def light_floor(
    exercise: ExerciseEntity, weight_type: str, coach: CoachSettingsEntity
) -> Decimal | None:
    """Nothing is lighter than the empty bar; None leaves it to the step."""
    if exercise.equipment == Equipment.BARBELL and weight_type == WeightType.TOTAL:
        return coach.bar_weight
    return None
