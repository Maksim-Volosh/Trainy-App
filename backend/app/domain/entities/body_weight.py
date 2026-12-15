from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class BodyWeightEntity:
    id: int
    weighed_on: date
    kg: Decimal
