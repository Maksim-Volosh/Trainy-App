from dataclasses import dataclass
from datetime import date

from app.engine.types import BreakReason


@dataclass(frozen=True)
class PlanChangeEntity:
    """One planned workout moved to another date or skipped; the schedule stays."""

    day_id: int
    original_date: date
    moved_to: date | None  # None: skipped
    reason: BreakReason | None


@dataclass(frozen=True)
class PlannedWorkoutEntity:
    on: date
    day_id: int
    day_name: str
    original_date: date  # the date of the schedule, other than date after a move
