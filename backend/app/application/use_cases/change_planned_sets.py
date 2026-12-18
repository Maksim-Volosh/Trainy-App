from app.domain.exceptions import ProgramNotFoundError
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork


class ChangePlannedSets:
    """The user answered that the plan should have the sets (and reps) they really do."""

    def __init__(self, programs: IProgramRepository, uow: IUnitOfWork) -> None:
        self._programs = programs
        self._uow = uow

    async def execute(
        self, user_id: int, exercise_id: int, sets: int, reps: int | None = None
    ) -> None:
        if await self._programs.set_planned(user_id, exercise_id, sets, reps) == 0:
            raise ProgramNotFoundError
        await self._uow.commit()
