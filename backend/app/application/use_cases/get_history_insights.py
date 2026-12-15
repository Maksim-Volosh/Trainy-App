from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.history_insights import HistoryInsights, history_insights


class GetHistoryInsights:
    def __init__(self, exercises: IExerciseRepository, log: IWorkoutLogRepository) -> None:
        self._exercises = exercises
        self._log = log

    async def execute(self, user_id: int) -> HistoryInsights | None:
        exercises = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        return history_insights(await self._log.list_all(user_id), exercises)
