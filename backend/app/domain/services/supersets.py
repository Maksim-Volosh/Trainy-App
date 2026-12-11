"""Pairs of exercises done in turns: the two that share a group number."""

from collections.abc import Sequence

from app.domain.entities.workout import WorkoutExerciseEntity


def partner_of(
    items: Sequence[WorkoutExerciseEntity], item: WorkoutExerciseEntity
) -> WorkoutExerciseEntity | None:
    """None for a lone exercise, also one whose pair was removed."""
    if item.superset_group is None:
        return None
    others = [o for o in items if o.superset_group == item.superset_group and o.id != item.id]
    return others[0] if len(others) == 1 else None
