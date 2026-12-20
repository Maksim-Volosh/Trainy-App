"""simple usage events for the owner's statistics

Revision ID: x030
Revises: x029

A new table only: `main` does not know it. No texts, no personal data.
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x030"
down_revision: str | None = "x029"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("name", sa.String(32), nullable=False),
        sa.Column("detail", sa.String(32), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_events_user_created", "events", ["user_id", "created_at"])
    op.create_index("ix_events_name_created", "events", ["name", "created_at"])


def downgrade() -> None:
    op.drop_table("events")
