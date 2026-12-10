from app.domain.entities.program import ProgramEntity, ProgramSummaryEntity
from app.domain.exceptions import ProgramNotFoundError
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork


class ManagePrograms:
    """Reading, choosing and removing programs: one step each."""

    def __init__(self, programs: IProgramRepository, uow: IUnitOfWork) -> None:
        self._programs = programs
        self._uow = uow

    async def list_all(self, user_id: int) -> list[ProgramSummaryEntity]:
        return await self._programs.list_summaries(user_id)

    async def get(self, user_id: int, program_id: int) -> ProgramEntity:
        program = await self._programs.get(program_id, user_id)
        if program is None:
            raise ProgramNotFoundError
        return program

    async def activate(self, user_id: int, program_id: int) -> None:
        await self.get(user_id, program_id)
        await self._programs.activate(program_id, user_id)
        await self._uow.commit()

    async def delete(self, user_id: int, program_id: int) -> None:
        await self.get(user_id, program_id)
        await self._programs.delete(program_id)
        await self._uow.commit()
