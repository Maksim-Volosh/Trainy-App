"""Planned workouts moved to another date or skipped.

Revision ID: 0010
Revises: 0009
"""

import sqlalchemy as sa

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "plan_changes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column(
            "day_id",
            sa.Integer(),
            sa.ForeignKey("program_days.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("original_date", sa.Date(), nullable=False),
        sa.Column("moved_to", sa.Date()),
        sa.Column("reason", sa.String(16)),
        sa.UniqueConstraint("user_id", "day_id", "original_date"),
    )
    op.create_index("ix_plan_changes_day_id", "plan_changes", ["day_id"])


def downgrade() -> None:
    op.drop_table("plan_changes")
