from dataclasses import dataclass
from decimal import Decimal

from app.application.use_cases.get_progress import GetProgress
from app.domain.exceptions import WorkoutNotFoundError
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.engine.progress import Status


def _told(status: Status) -> Status:
    """Growing slowly is told as growing, so a move between the two is no change."""
    return Status.GROWING if status == Status.SLOW else status


@dataclass(frozen=True)
class ProgressChange:
    exercise_id: int
    name: str
    before: Status  # LOW_DATA when there was nothing to judge by
    after: Status
    level_before: Decimal | None = None  # the typical result, as a weight for one repetition
    level_after: Decimal | None = None


class GetProgressChanges:
    """Which exercises of a workout changed their progress because of it.

    The progress is read twice: with the history up to the workout and with the workout.
    """

    def __init__(self, log: IWorkoutLogRepository, progress: GetProgress) -> None:
        self._log = log
        self._progress = progress

    async def execute(self, user_id: int, workout_id: int) -> list[ProgressChange]:
        workouts = await self._log.list_all(user_id)
        target = next((w for w in workouts if w.id == workout_id), None)
        if target is None:
            raise WorkoutNotFoundError
        key = (target.performed_on, target.id)
        earlier = [w for w in workouts if (w.performed_on, w.id) < key]
        day = target.performed_on
        before = await self._progress.execute(user_id, day, "stage", [*earlier])
        after = await self._progress.execute(user_id, day, "stage", [*earlier, target])
        was = {row.exercise_id: row.status for row in before.exercises}
        levels = {row.exercise_id: row.level for row in before.exercises}
        done = {item.exercise_id for item in target.exercises if item.sets}
        changes = []
        for row in after.exercises:
            if row.exercise_id not in done:
                continue
            previous = was.get(row.exercise_id, Status.LOW_DATA)
            if _told(previous) != _told(row.status):
                changes.append(
                    ProgressChange(
                        row.exercise_id,
                        row.name,
                        previous,
                        row.status,
                        levels.get(row.exercise_id),
                        row.level,
                    )
                )
        return changes
