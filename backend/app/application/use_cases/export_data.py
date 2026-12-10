from datetime import date

from app.application.services.export_csv import workouts_to_csv
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.messenger import IMessenger
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository


class ExportData:
    def __init__(
        self,
        log: IWorkoutLogRepository,
        exercises: IExerciseRepository,
        exercise_settings: IExerciseSettingsRepository,
        messenger: IMessenger,
    ) -> None:
        self._log = log
        self._exercises = exercises
        self._exercise_settings = exercise_settings
        self._messenger = messenger

    async def execute(self, user_id: int, telegram_id: int, today: date) -> None:
        """The bot sends the file to the user's chat."""
        workouts = await self._log.list_all(user_id)
        exercises = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        settings = {}
        for exercise_id in {i.exercise_id for w in workouts for i in w.exercises}:
            own = await self._exercise_settings.get(user_id, exercise_id)
            if own is not None:
                settings[exercise_id] = own
        content = workouts_to_csv(workouts, exercises, settings)
        await self._messenger.send_file(telegram_id, f"trainy_{today.isoformat()}.csv", content)
