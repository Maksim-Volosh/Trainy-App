from datetime import date
from typing import Any

from sqlalchemy import func, literal, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.start_path import IconState, PathState
from app.domain.interfaces.start_path_repository import IStartPathRepository
from app.infrastructure.models import UserModel


def map_json_to_path_state(data: dict[str, Any] | None) -> PathState:
    data = data or {}
    first = data.get("path_first_seen_on")
    finished = data.get("path_finished_on")
    icons = {icon.value: icon for icon in IconState}
    return PathState(
        first_seen_on=None if first is None else date.fromisoformat(first),
        finished_on=None if finished is None else date.fromisoformat(finished),
        hidden=bool(data.get("path_hidden", False)),
        skipped=tuple(str(s) for s in data.get("path_skipped", ())),
        seen=tuple(str(s) for s in data.get("path_seen", ())),
        celebrated=tuple(str(s) for s in data.get("path_celebrated", ())),
        history_none=bool(data.get("path_history_none", False)),
        icon=icons.get(data.get("path_icon", "")),
    )


def _json(state: PathState) -> dict[str, Any]:
    return {
        "path_finished_on": None if state.finished_on is None else state.finished_on.isoformat(),
        "path_hidden": state.hidden,
        "path_skipped": list(state.skipped),
        "path_seen": list(state.seen),
        "path_celebrated": list(state.celebrated),
        "path_history_none": state.history_none,
        "path_icon": None if state.icon is None else state.icon.value,
    }


def _coach_or_empty() -> Any:
    return func.coalesce(UserModel.coach, literal({}, JSONB))


class StartPathRepository(IStartPathRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, user_id: int) -> PathState:
        coach = await self._session.scalar(select(UserModel.coach).where(UserModel.id == user_id))
        return map_json_to_path_state(coach)

    async def claim_first_view(
        self,
        user_id: int,
        day: date,
        seen: tuple[str, ...],
        celebrated: tuple[str, ...],
        hidden: bool,
    ) -> bool:
        statement = (
            update(UserModel)
            .where(UserModel.id == user_id, UserModel.coach["path_first_seen_on"].astext.is_(None))
            .values(
                coach=_coach_or_empty().concat(
                    {
                        "path_first_seen_on": day.isoformat(),
                        "path_seen": list(seen),
                        "path_celebrated": list(celebrated),
                        "path_hidden": hidden,
                    }
                )
            )
            .returning(UserModel.id)
        )
        return await self._session.scalar(statement) is not None

    async def save(self, user_id: int, state: PathState) -> None:
        await self._session.execute(
            update(UserModel)
            .where(UserModel.id == user_id)
            .values(coach=_coach_or_empty().concat(_json(state)))
        )
