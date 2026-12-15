"""Whether the app helps with the first weight of an exercise, and where it starts."""

from decimal import Decimal

from app.domain.entities.exercise import ExerciseEntity, WeightType
from app.domain.entities.preferences import CoachSettingsEntity, Experience
from app.engine.config import EngineConfig
from app.engine.probe import light_weight
from app.engine.types import WeightType as EngineWeightType


def helps_with_first_weight(coach: CoachSettingsEntity, experience: Experience | None) -> bool:
    if coach.first_weight_help is not None:
        return coach.first_weight_help
    return experience in (Experience.BEGINNER, Experience.UP_TO_YEAR)


def light_start(
    exercise: ExerciseEntity,
    weight_type: WeightType,
    coach: CoachSettingsEntity,
    experience: Experience | None,
    config: EngineConfig,
) -> Decimal | None:
    if not helps_with_first_weight(coach, experience):
        return None
    weight = light_weight(
        exercise.equipment, exercise.is_compound, EngineWeightType(weight_type), config
    )
    # A barbell cannot be lighter than the bar of this gym.
    if weight is not None and exercise.equipment == "barbell" and coach.bar_weight > 0:
        return coach.bar_weight
    return weight
