"""when the user was warned that an account unused for a long time will be deleted

Revision ID: x024
Revises: x023

Additive and nullable: `main` ignores the column.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x024"
down_revision: str | None = "x023"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "users", sa.Column("inactivity_warned_at", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("users", "inactivity_warned_at")
