"""program adjustments: what was left out of a made program because of an area

Revision ID: x010
Revises: x009
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "x010"
down_revision: str | None = "x009"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("programs", sa.Column("adjustments", postgresql.JSONB, nullable=True))


def downgrade() -> None:
    op.drop_column("programs", "adjustments")
