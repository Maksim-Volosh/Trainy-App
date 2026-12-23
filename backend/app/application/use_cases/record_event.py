from app.domain.interfaces.event_repository import IEventRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork

# Only these are kept: the list is the whole of what the app tells about its use.
EVENT_NAMES = frozenset(
    {
        "app_open",
        "tour_start",
        "tour_skip",
        "tour_done",
        "onboarding_step",
        "onboarding_done",
        "path_step_done",
        "path_skip",
        "path_hide",
        "path_milestone",
        "targets_why_open",
        "targets_classic",
        "targets_kept",
        "stuck_taken",
    }
)


class RecordEvent:
    def __init__(self, events: IEventRepository, uow: IUnitOfWork) -> None:
        self._events = events
        self._uow = uow

    async def execute(self, user_id: int, name: str, detail: str | None) -> None:
        if name not in EVENT_NAMES:
            return
        await self._events.add(user_id, name, detail[:32] if detail else None)
        await self._uow.commit()
