from dataclasses import replace

from app.domain.entities.start_path import IconState, Milestone, StepId
from app.domain.interfaces.start_path_repository import IStartPathRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.domain.services.start_path import SKIPPABLE


class ManageStartPath:
    """What the user does with the card: put a step off, bring it back, hide the card."""

    def __init__(self, path: IStartPathRepository, uow: IUnitOfWork) -> None:
        self._path = path
        self._uow = uow

    async def skip(self, user_id: int, step: StepId) -> None:
        if step not in SKIPPABLE:
            return
        state = await self._path.get(user_id)
        if step.value in state.skipped:
            return
        await self._path.save(user_id, replace(state, skipped=(*state.skipped, step.value)))
        await self._uow.commit()

    async def unskip(self, user_id: int, step: StepId) -> None:
        state = await self._path.get(user_id)
        kept = tuple(s for s in state.skipped if s != step.value)
        if kept != state.skipped:
            await self._path.save(user_id, replace(state, skipped=kept))
            await self._uow.commit()

    async def hide(self, user_id: int) -> None:
        state = await self._path.get(user_id)
        if not state.hidden:
            await self._path.save(user_id, replace(state, hidden=True))
            await self._uow.commit()

    async def start_from_zero(self, user_id: int) -> None:
        state = await self._path.get(user_id)
        if not state.history_none:
            await self._path.save(user_id, replace(state, history_none=True))
            await self._uow.commit()

    async def set_icon(self, user_id: int, icon: IconState) -> None:
        state = await self._path.get(user_id)
        # "Added" is never taken back: the user may remove the icon, the step was done.
        if state.icon == IconState.ADDED or state.icon == icon:
            return
        await self._path.save(user_id, replace(state, icon=icon))
        await self._uow.commit()

    async def acknowledge(
        self, user_id: int, news: list[StepId], celebrated: list[Milestone]
    ) -> None:
        """The user was told about these steps and these milestones."""
        state = await self._path.get(user_id)
        seen = tuple(dict.fromkeys([*state.seen, *(s.value for s in news)]))
        done = tuple(dict.fromkeys([*state.celebrated, *(m.value for m in celebrated)]))
        if (seen, done) != (state.seen, state.celebrated):
            await self._path.save(user_id, replace(state, seen=seen, celebrated=done))
            await self._uow.commit()
