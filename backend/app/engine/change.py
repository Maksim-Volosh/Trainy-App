"""What to change when an exercise has stood still, and only once training is regular.

Irregular training explains a standstill by itself, so nothing else is advised until it is
even; then first one more set, and later a similar exercise.
"""

from datetime import date, timedelta
from enum import StrEnum
from itertools import pairwise

from app.engine.config import EngineConfig
from app.engine.progress import Status


class Change(StrEnum):
    REGULAR = "regular"  # train evenly first
    ADD_SET = "add_set"
    REPLACE = "replace"


def _regular(days: list[date], today: date, window: int, config: EngineConfig) -> bool:
    start = today - timedelta(days=window)
    recent = [d for d in days if start < d <= today]
    if len(recent) < window / 7 * float(config.reason_exercise_per_week):
        return False
    return all((b - a).days <= config.reason_gap_days for a, b in pairwise([*recent, today]))


def advise_change(
    status: Status, since: date | None, days: list[date], today: date, config: EngineConfig
) -> Change | None:
    """`days` are the days of the exercise, oldest first; `since` is when it stopped moving."""
    if status not in (Status.HOLDING, Status.PLATEAU, Status.DECLINE) or since is None:
        return None
    stuck = (today - since).days
    if stuck < config.change_sets_days:
        return None
    if not _regular(days, today, config.change_sets_days, config):
        return Change.REGULAR
    if stuck >= config.change_replace_days and _regular(
        days, today, config.change_replace_days, config
    ):
        return Change.REPLACE
    return Change.ADD_SET
