import json
from decimal import Decimal
from pathlib import Path

from app.domain.entities.exercise import (
    Equipment,
    ExerciseEntity,
    MovementType,
    Muscle,
    WeightType,
)

_FILE = Path(__file__).parents[2] / "alembic/data/library_v1.json"

# The seeded library as entities, by slug: what the program builders get from the database.
ENTITIES: dict[str, ExerciseEntity] = {
    row["slug"]: ExerciseEntity(
        id=number,
        owner_id=None,
        name=row["name_ru"],
        name_en=row["name_en"],
        slug=row["slug"],
        synonyms=tuple(row["synonyms"]),
        primary_muscles=tuple(Muscle(m) for m in row["primary_muscles"]),
        secondary_muscles=tuple(Muscle(m) for m in row["secondary_muscles"]),
        equipment=Equipment(row["equipment"]),
        movement_type=MovementType(row["movement_type"]),
        is_compound=row["is_compound"],
        weight_type=WeightType(row["weight_type"]),
        step=Decimal(row["step"]),
        images=(),
        technique=(),
    )
    for number, row in enumerate(json.loads(_FILE.read_text()), start=1)
}
