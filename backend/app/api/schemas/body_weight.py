from datetime import date
from typing import Annotated

from pydantic import BaseModel, Field

from app.domain.entities.body_weight import BodyWeightEntity


class BodyWeightData(BaseModel):
    id: int
    weighed_on: date
    kg: float


class BodyWeightRequest(BaseModel):
    kg: Annotated[float, Field(ge=30, le=300)]
    today: date  # the date of the user, a weighing is never later
    weighed_on: date | None = None


def map_entity_to_data(item: BodyWeightEntity) -> BodyWeightData:
    return BodyWeightData(id=item.id, weighed_on=item.weighed_on, kg=float(item.kg))
