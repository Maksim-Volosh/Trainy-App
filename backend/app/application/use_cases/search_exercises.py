from app.domain.entities.exercise import Equipment, ExerciseEntity, Muscle
from app.domain.interfaces.exercise_repository import IExerciseRepository


class SearchExercises:
    def __init__(self, exercises: IExerciseRepository) -> None:
        self._exercises = exercises

    async def execute(
        self, user_id: int, query: str, muscle: Muscle | None, equipment: Equipment | None
    ) -> list[ExerciseEntity]:
        return await self._exercises.search(user_id, query, muscle, equipment)
