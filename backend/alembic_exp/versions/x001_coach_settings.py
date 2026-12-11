"""coach settings

Revision ID: x001
Revises:
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision: str = "x001"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("coach", JSONB, nullable=True))


def downgrade() -> None:
    op.drop_column("users", "coach")
