"""Whether even targets are asked of an exercise: one answer for every place that advises."""

from app.domain.entities.preferences import CoachSettingsEntity


def even_targets_on(coach: CoachSettingsEntity) -> bool:
    return coach.even_targets
