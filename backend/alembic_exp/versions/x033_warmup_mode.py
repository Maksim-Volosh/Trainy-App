"""the owner's choice of warm-up for an exercise of a program

Revision ID: x033
Revises: x032

A new nullable column on two tables, so that `main` ignores it: NULL is the full warm-up.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x033"
down_revision: str | None = "x032"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("program_exercises", sa.Column("warmup", sa.String(8), nullable=True))
    op.add_column("workout_exercises", sa.Column("warmup", sa.String(8), nullable=True))


def downgrade() -> None:
    op.drop_column("workout_exercises", "warmup")
    op.drop_column("program_exercises", "warmup")
