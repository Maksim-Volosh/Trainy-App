"""Where a set to the limit without someone beside may leave the person under the bar."""

from app.domain.entities.exercise import Equipment, ExerciseEntity, MovementType

_OVER_THE_BODY = (MovementType.HORIZONTAL_PRESS, MovementType.SQUAT, MovementType.ELBOW_EXTENSION)


def needs_spotter(exercise: ExerciseEntity) -> bool:
    return exercise.equipment == Equipment.BARBELL and exercise.movement_type in _OVER_THE_BODY
