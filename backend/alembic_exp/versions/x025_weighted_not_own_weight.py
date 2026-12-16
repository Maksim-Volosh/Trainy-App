"""equipment: dips and Svend presses with a plate or a belt are not "own weight"

Revision ID: x025
Revises: x024

By the owner: you count the weight of the plate or the belt there, not your own. They move to
"other"; the value is one `main` knows.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x025"
down_revision: str | None = "x024"
branch_labels: str | None = None
depends_on: str | None = None

_NAMES = (
    "Отжимания на брусьях с отягощением",
    "Жим Свенда на наклонной скамье",
    "Жим Свенда на скамье",
    "Жим Свенда с отягощением",
)


def _move(source: str, target: str) -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE exercises SET equipment = :target "
            "WHERE owner_id IS NULL AND equipment = :source AND name_ru = ANY(:names)"
        ).bindparams(sa.bindparam("names", type_=sa.ARRAY(sa.String))),
        {"source": source, "target": target, "names": list(_NAMES)},
    )


def upgrade() -> None:
    _move("bodyweight", "other")


def downgrade() -> None:
    _move("other", "bodyweight")
