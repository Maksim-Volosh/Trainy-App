from dataclasses import dataclass
from datetime import datetime

from app.application.use_cases.finish_workout import FinishWorkout
from app.domain.entities.exercise import RecordType
from app.domain.entities.workout import WorkoutEntity
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.domain.services.journal import performances, records_by_set
from app.engine.config import EngineConfig
from app.engine.records import Record, RecordColor


@dataclass(frozen=True)
class HistoryItem:
    workout: WorkoutEntity
    exercises: tuple[str, ...]  # names, in the order done
    sets: int
    gold: int
    blue: int


class ListHistory:
    def __init__(
        self,
        log: IWorkoutLogRepository,
        exercises: IExerciseRepository,
        finish: FinishWorkout,
        config: EngineConfig,
    ) -> None:
        self._log = log
        self._exercises = exercises
        self._finish = finish
        self._config = config

    async def execute(self, user_id: int, now: datetime) -> list[HistoryItem]:
        """Finished workouts, newest first."""
        await self._finish.close_stale(user_id, now)
        workouts = await self._log.list_all(user_id)
        exercises = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        records: dict[int, Record] = {}
        for exercise_id in {i.exercise_id for w in workouts for i in w.exercises}:
            known = exercises.get(exercise_id)
            if known is not None and known.record_type != RecordType.WEIGHTED:
                continue
            records |= records_by_set(performances(workouts, exercise_id), self._config)
        result = []
        for workout in reversed(workouts):
            if workout.is_active:
                continue
            done = [i for i in workout.exercises if i.sets]
            colors = [records[s.id].color for i in done for s in i.sets if s.id in records]
            result.append(
                HistoryItem(
                    workout=workout,
                    exercises=tuple(exercises[i.exercise_id].name for i in done),
                    sets=sum(len(i.sets) for i in done),
                    gold=colors.count(RecordColor.GOLD),
                    blue=colors.count(RecordColor.BLUE),
                )
            )
        return result
