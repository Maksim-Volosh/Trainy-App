from datetime import date

from app.domain.entities.plan import PlanChangeEntity, PlannedWorkoutEntity
from app.domain.exceptions import ProgramNotFoundError
from app.domain.interfaces.plan_repository import IPlanRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.services.schedule import planned_workouts


class ManagePlan:
    def __init__(
        self, programs: IProgramRepository, plan: IPlanRepository, uow: IUnitOfWork
    ) -> None:
        self._programs = programs
        self._plan = plan
        self._uow = uow

    async def list_planned(
        self, user_id: int, start: date, end: date
    ) -> list[PlannedWorkoutEntity]:
        """Planned workouts of the active program."""
        for summary in await self._programs.list_summaries(user_id):
            if not summary.is_active:
                continue
            program = await self._programs.get(summary.id, user_id)
            if program is not None:
                changes = await self._plan.list_all(user_id)
                return planned_workouts(program, changes, start, end)
        return []

    async def change(self, user_id: int, change: PlanChangeEntity) -> None:
        """Move or skip one planned workout."""
        if await self._programs.get_day(change.day_id, user_id) is None:
            raise ProgramNotFoundError
        await self._plan.save(user_id, change)
        await self._uow.commit()
