from app.domain.entities.exercise import ExerciseEntity, Muscle

# A heavy press warms the triceps and a heavy row the biceps: their own warm-up is not needed
# after it. The other helping muscles are linked too loosely to count.
_WARMED_BY_HELPING = frozenset({Muscle.TRICEPS, Muscle.BICEPS})


def warmed_by(exercise: ExerciseEntity) -> frozenset[Muscle]:
    """The muscles that a worked exercise has warmed for the exercises after it.

    Its own muscles always; the arms it helped with only after a basic (compound) exercise,
    an isolation exercise warms nothing but its own muscle.
    """
    warmed = set(exercise.primary_muscles)
    if exercise.is_compound:
        warmed |= _WARMED_BY_HELPING & set(exercise.secondary_muscles)
    return frozenset(warmed)
