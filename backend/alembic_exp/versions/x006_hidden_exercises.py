"""hidden exercises: in the library but left out of the search (for now: cardio)

Revision ID: x006
Revises: x005
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x006"
down_revision: str | None = "x005"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "exercises",
        sa.Column("hidden", sa.Boolean, nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("exercises", "hidden")
