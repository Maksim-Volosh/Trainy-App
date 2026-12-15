"""how an exercise is recorded (weight and reps, time or cardio) and the distance of a set

Revision ID: x012
Revises: x011
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x012"
down_revision: str | None = "x011"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "exercises",
        sa.Column("record_type", sa.String(16), nullable=False, server_default="weighted"),
    )
    op.add_column("sets", sa.Column("distance_km", sa.Numeric(6, 2), nullable=True))


def downgrade() -> None:
    op.drop_column("sets", "distance_km")
    op.drop_column("exercises", "record_type")
