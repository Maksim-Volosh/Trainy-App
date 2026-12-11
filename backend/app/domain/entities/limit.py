from dataclasses import dataclass
from datetime import date

from app.domain.entities.preferences import Area


@dataclass(frozen=True)
class NewLimitEntity:
    """ "It hurts": a place the user marked until they say it is gone."""

    user_id: int
    area: Area
    exercise_id: int | None  # None: said about the body, not about one exercise
    workout_id: int | None
    started_on: date
    ask_on: date  # when to ask how it is now


@dataclass(frozen=True)
class LimitEntity(NewLimitEntity):
    id: int
