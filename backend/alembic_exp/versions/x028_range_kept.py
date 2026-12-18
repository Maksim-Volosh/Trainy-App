"""the user keeps the planned range of an exercise after being asked about another style

Revision ID: x028
Revises: x027

Additive with a server default: `main` ignores the column.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x028"
down_revision: str | None = "x027"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "exercise_settings",
        sa.Column("range_kept", sa.Boolean(), server_default=sa.false(), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("exercise_settings", "range_kept")
