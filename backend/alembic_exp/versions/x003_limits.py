""" "it hurts": limits and the mark on a workout exercise

Revision ID: x003
Revises: x002
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x003"
down_revision: str | None = "x002"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "limits",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer,
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("area", sa.String(16), nullable=False),
        sa.Column("exercise_id", sa.Integer, sa.ForeignKey("exercises.id", ondelete="CASCADE")),
        sa.Column("workout_id", sa.Integer, sa.ForeignKey("workouts.id", ondelete="SET NULL")),
        sa.Column("started_on", sa.Date, nullable=False),
        sa.Column("ask_on", sa.Date, nullable=False),
        sa.Column("ended_on", sa.Date),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_limits_user_id", "limits", ["user_id"])
    op.add_column("workout_exercises", sa.Column("pain_area", sa.String(16), nullable=True))


def downgrade() -> None:
    op.drop_column("workout_exercises", "pain_area")
    op.drop_table("limits")
