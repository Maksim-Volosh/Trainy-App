"""the journal of weighings

Revision ID: x014
Revises: x013
"""

import sqlalchemy as sa

from alembic import op

revision: str = "x014"
down_revision: str | None = "x013"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "body_weights",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("weighed_on", sa.Date, nullable=False),
        sa.Column("kg", sa.Numeric(5, 1), nullable=False),
        sa.UniqueConstraint("user_id", "weighed_on", name="uq_body_weights_user_day"),
    )


def downgrade() -> None:
    op.drop_table("body_weights")
