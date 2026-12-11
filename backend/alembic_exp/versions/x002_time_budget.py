"""time budget of a workout and the main exercises of a program

Revision ID: x002
Revises: x001
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision: str = "x002"
down_revision: str | None = "x001"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("workouts", sa.Column("time_budget", sa.SmallInteger, nullable=True))
    op.add_column("workouts", sa.Column("trimmed", JSONB, nullable=True))
    op.add_column("program_exercises", sa.Column("priority", sa.Boolean, nullable=True))


def downgrade() -> None:
    op.drop_column("program_exercises", "priority")
    op.drop_column("workouts", "trimmed")
    op.drop_column("workouts", "time_budget")
