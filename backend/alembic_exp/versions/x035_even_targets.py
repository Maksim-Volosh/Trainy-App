"""even targets of one exercise

Revision ID: x035
Revises: x034

A column with no value for the rows there are, so that `main` ignores it. The switch of
the whole user lives in `users.coach`, which needs no revision.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x035"
down_revision: str | None = "x034"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("exercise_settings", sa.Column("even_targets", sa.Boolean(), nullable=True))


def downgrade() -> None:
    op.drop_column("exercise_settings", "even_targets")
