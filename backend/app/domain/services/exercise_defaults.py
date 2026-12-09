from decimal import Decimal

from app.domain.entities.exercise import Equipment

_STEP_BY_EQUIPMENT = {
    Equipment.MACHINE: Decimal("5"),
    Equipment.CABLE: Decimal("5"),
}
_DEFAULT_STEP = Decimal("2.5")


class ExerciseDefaults:
    def __init__(self, rest_compound_seconds: int, rest_isolation_seconds: int) -> None:
        self._rest_compound_seconds = rest_compound_seconds
        self._rest_isolation_seconds = rest_isolation_seconds

    def step(self, equipment: Equipment) -> Decimal:
        return _STEP_BY_EQUIPMENT.get(equipment, _DEFAULT_STEP)

    def rest_seconds(self, is_compound: bool) -> int:
        return self._rest_compound_seconds if is_compound else self._rest_isolation_seconds
