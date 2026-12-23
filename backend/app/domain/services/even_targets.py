"""Whether even targets are asked of an exercise: one answer for every place that advises."""

from app.domain.entities.exercise import ExerciseSettingsEntity
from app.domain.entities.preferences import CoachSettingsEntity


def even_targets_on(coach: CoachSettingsEntity, own: ExerciseSettingsEntity | None) -> bool:
    return coach.even_targets and (own is None or own.even_targets is not False)
