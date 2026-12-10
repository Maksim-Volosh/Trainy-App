from dataclasses import asdict, replace

from app.domain.entities.program import ProgramDraft
from app.domain.exceptions import ExerciseNotFoundError, ProgramNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork


def _apply_defaults(draft: ProgramDraft) -> ProgramDraft:
    """Exercises without settings of their own take the program's."""
    shared = asdict(draft.defaults)
    days = tuple(
        replace(
            day,
            exercises=tuple(
                item if item.custom else replace(item, **shared) for item in day.exercises
            ),
        )
        for day in draft.days
    )
    return replace(draft, days=days)


class SaveProgram:
    def __init__(
        self,
        programs: IProgramRepository,
        exercises: IExerciseRepository,
        uow: IUnitOfWork,
    ) -> None:
        self._programs = programs
        self._exercises = exercises
        self._uow = uow

    async def _check_exercises(self, user_id: int, draft: ProgramDraft) -> None:
        library = await self._exercises.search(user_id, "", None, None)
        visible = {exercise.id for exercise in library}
        if any(item.exercise_id not in visible for day in draft.days for item in day.exercises):
            raise ExerciseNotFoundError

    async def execute(self, user_id: int, program_id: int | None, draft: ProgramDraft) -> int:
        """Create the program without an ID, otherwise replace its content."""
        await self._check_exercises(user_id, draft)
        draft = _apply_defaults(draft)
        if program_id is None:
            program_id = await self._programs.create(user_id, draft)
        elif await self._programs.get(program_id, user_id) is None:
            raise ProgramNotFoundError
        else:
            await self._programs.replace(program_id, draft)
        await self._uow.commit()
        return program_id
