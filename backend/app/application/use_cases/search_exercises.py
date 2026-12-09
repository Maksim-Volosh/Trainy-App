from app.domain.entities.exercise import Equipment, ExerciseEntity, Muscle
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.workout_repository import IWorkoutRepository


class SearchExercises:
    def __init__(self, exercises: IExerciseRepository, workouts: IWorkoutRepository) -> None:
        self._exercises = exercises
        self._workouts = workouts

    async def execute(
        self, user_id: int, query: str, muscle: Muscle | None, equipment: Equipment | None
    ) -> tuple[list[ExerciseEntity], set[int]]:
        """Return the matches and the IDs of exercises the user has already done."""
        found = await self._exercises.search(user_id, query, muscle, equipment)
        done = await self._workouts.used_exercise_ids(user_id)
        if not query.strip():
            # Without a query there is no relevance to preserve: done ones go first.
            found.sort(key=lambda exercise: exercise.id not in done)
        return found, done
