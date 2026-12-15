"""equipment: cardio machines are machines, crunches with a dumbbell are with a dumbbell

Revision ID: x018
Revises: x017

By the owner: some cardio and abs with weight stood under "own weight".
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x018"
down_revision: str | None = "x017"
branch_labels: str | None = None
depends_on: str | None = None

# Treadmill, stepper and ski ergometer are machines, not own weight.
_CARDIO = "record_type = 'cardio' AND equipment = 'bodyweight'"
_CRUNCH = "name_ru = 'Русские скручивания с гантелью'"


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(f"UPDATE exercises SET equipment = 'machine' WHERE owner_id IS NULL AND {_CARDIO}")
    )
    bind.execute(
        sa.text(f"UPDATE exercises SET equipment = 'dumbbell' WHERE owner_id IS NULL AND {_CRUNCH}")
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "UPDATE exercises SET equipment = 'bodyweight' WHERE owner_id IS NULL "
            "AND record_type = 'cardio' AND name_ru IN ('Бег на беговой дорожке', "
            "'Лыжный эргометр', 'Степпер', 'Ходьба на беговой дорожке', 'Ходьба на степпере')"
        )
    )
    bind.execute(
        sa.text(
            f"UPDATE exercises SET equipment = 'bodyweight' WHERE owner_id IS NULL AND {_CRUNCH}"
        )
    )
