"""workouts of a light week

Revision ID: x036
Revises: x035

A column with a default for the rows there are, so that `main` ignores it. The week that is
on lives in `users.coach`, which needs no revision.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x036"
down_revision: str | None = "x035"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "workouts",
        sa.Column("light_week", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("workouts", "light_week")
